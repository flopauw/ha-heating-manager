"""Admin-only local configuration and preview API. No device writes."""
import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.util import dt as dt_util
from .const import DOMAIN
from .alerts import open_window_alerts
from .actuation import plan_room
from .discovery import is_temperature

def manager_for(hass):
    entries = [e for e in hass.config_entries.async_entries(DOMAIN)
               if getattr(e, "runtime_data", None) is not None]
    if len(entries) != 1:
        raise ValueError("Heating Manager is not loaded")
    return entries[0].runtime_data

def register_api(hass):
    if hass.data.get(f"{DOMAIN}_api_registered"):
        return
    for handler in (get_config, save_config, get_preview, get_devices, set_hold, get_history, control_status, control_set):
        websocket_api.async_register_command(hass, handler)
    hass.data[f"{DOMAIN}_api_registered"] = True

@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/config/get"})
@websocket_api.require_admin
@websocket_api.async_response
async def get_config(hass, connection, msg):
    try:
        connection.send_result(msg["id"], manager_for(hass).configuration())
    except ValueError as exc:
        connection.send_error(msg["id"], "not_loaded", str(exc))

@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/config/save", vol.Required("config"): dict})
@websocket_api.require_admin
@websocket_api.async_response
async def save_config(hass, connection, msg):
    try:
        manager = manager_for(hass)
        result = await manager.replace_configuration(msg["config"])
        manager.control.request_tick()
        connection.send_result(msg["id"], result)
    except (ValueError, TypeError, KeyError) as exc:
        connection.send_error(msg["id"], "invalid_config", str(exc))

@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/preview"})
@websocket_api.require_admin
@websocket_api.async_response
async def get_preview(hass, connection, msg):
    try:
        manager = manager_for(hass)
        connection.send_result(msg["id"], sample_preview(hass, manager))
    except (ValueError, TypeError, KeyError) as exc:
        connection.send_error(msg["id"], "preview_failed", str(exc))

@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/devices"})
@websocket_api.require_admin
@websocket_api.async_response
async def get_devices(hass, connection, msg):
    result = []
    for state in hass.states.async_all():
        domain = state.domain
        if domain not in ("climate", "binary_sensor", "sensor", "person"):
            continue
        if domain == "sensor" and not is_temperature(state.attributes):
            continue
        if domain == "binary_sensor" and state.attributes.get("device_class") not in ("window", "door", "opening"):
            continue
        result.append({"entity_id": state.entity_id, "name": state.name, "domain": domain,
                       "available": state.state not in ("unknown", "unavailable")})
    connection.send_result(msg["id"], sorted(result, key=lambda x: (x["domain"], x["name"])))

@websocket_api.websocket_command({
    vol.Required("type"): f"{DOMAIN}/hold/set",
    vol.Required("room_id"): str,
    vol.Required("kind"): vol.In(["auto", "next_phase", "duration", "permanent"]),
    vol.Optional("temperature"): vol.Any(int, float),
    vol.Optional("minutes", default=60): int,
    vol.Optional("override", default=False): bool,
})
@websocket_api.require_admin
@websocket_api.async_response
async def set_hold(hass, connection, msg):
    try:
        manager = manager_for(hass)
        result = await manager.set_hold(msg["room_id"], dt_util.now(), msg["kind"],
                                                msg.get("temperature"), msg["minutes"], msg["override"])
        manager.control.request_tick()
        connection.send_result(msg["id"], result)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        connection.send_error(msg["id"], "invalid_hold", str(exc))

@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/history", vol.Required("room_id"): str})
@websocket_api.require_admin
@websocket_api.async_response
async def get_history(hass, connection, msg):
    try:
        connection.send_result(msg["id"], manager_for(hass).history.export(msg["room_id"]))
    except ValueError as exc:
        connection.send_error(msg["id"], "not_loaded", str(exc))

def sample_preview(hass, manager):
    states, readings = {}, {}
    for entity in manager.referenced_entities():
        state = hass.states.get(entity)
        if state is not None:
            states[entity] = state.state
            readings[entity] = {"state": state.state, "last_changed": state.last_changed,
                                "current_temperature": state.attributes.get("current_temperature"),
                                "unit": state.attributes.get("unit_of_measurement") if state.domain == "sensor" else hass.config.units.temperature_unit}
    now = dt_util.now()
    results = manager.evaluate(states, now, readings)
    config = manager.configuration()
    devices = {}
    for room in config["rooms"]:
        for entity in room["thermostats"]:
            state = hass.states.get(entity)
            if state is not None:
                devices[entity] = {**state.attributes, "state": state.state,
                                   "unit": hass.config.units.temperature_unit}
        results[room["id"]]["proposed_actuation"] = plan_room(room, results[room["id"]], devices)
    return {"preview_only": not getattr(getattr(manager,"control",None),"active",False), "rooms": results,
            "alerts": open_window_alerts(config, readings, now)}

@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/control/status"})
@websocket_api.require_admin
@websocket_api.async_response
async def control_status(hass, connection, msg):
    connection.send_result(msg["id"], manager_for(hass).control.status())

@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/control/set",vol.Required("active"):bool,vol.Optional("legacy",default=[]):[str]})
@websocket_api.require_admin
@websocket_api.async_response
async def control_set(hass, connection, msg):
    try:
        runtime=manager_for(hass).control
        if msg["active"]:
            await runtime.activate(msg["legacy"])
        else:
            await runtime.disable()
        connection.send_result(msg["id"],runtime.status())
    except Exception as exc:
        connection.send_error(msg["id"],"control_failed",str(exc))
