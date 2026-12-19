"""HA Heating Manager: preview-only integration."""
from .const import DOMAIN, STORAGE_VERSION

async def async_setup_entry(hass, entry):
    from pathlib import Path
    from homeassistant.components import panel_custom
    from homeassistant.components.http import StaticPathConfig
    from homeassistant.helpers.storage import Store
    from .manager import HeatingManager
    from .runtime import Runtime
    from .websocket import register_api, sample_preview
    from datetime import timedelta
    from homeassistant.helpers.event import async_track_time_interval
    from homeassistant.core import callback
    from homeassistant.const import EVENT_STATE_CHANGED, EVENT_HOMEASSISTANT_STARTED
    store = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}")
    config = await store.async_load()
    if config is None:
        config = {"rooms": [], "rules": []}
    entry.runtime_data = HeatingManager(store, config)
    runtime = Runtime(hass, entry, entry.runtime_data, sample_preview)
    entry.runtime_data.control = runtime
    await runtime.setup()
    register_api(hass)
    url = "/ha_heating_manager_static/alpha-7/panel.js"
    if not hass.data.get(f"{DOMAIN}_static_registered"):
        await hass.http.async_register_static_paths([
            StaticPathConfig(url, str(Path(__file__).parent / "frontend" / "panel.js"), False)
        ])
        hass.data[f"{DOMAIN}_static_registered"] = True
    await panel_custom.async_register_panel(
        hass, frontend_url_path="heating-manager",
        webcomponent_name="heating-manager-panel-alpha7", module_url=url,
        sidebar_title="Heizungszentrale", sidebar_icon="mdi:radiator",
        require_admin=True, embed_iframe=False,
    )
    @callback
    def sample(_now):
        sample_preview(hass, entry.runtime_data)
    entry.async_on_unload(async_track_time_interval(hass, sample, timedelta(minutes=5)))
    entry.async_on_unload(async_track_time_interval(hass, runtime.tick, timedelta(seconds=30)))
    @callback
    def changed(event):
        entity=event.data.get("entity_id")
        # Climate state feedback is handled by the periodic safety pass,
        # avoiding command feedback loops.
        if entity in runtime.legacy or (entity and not entity.startswith("climate.") and entity in runtime.manager.referenced_entities()):
            runtime.request_tick()
    entry.async_on_unload(hass.bus.async_listen(EVENT_STATE_CHANGED, changed))
    sample(None)
    if hass.is_running:
        hass.async_create_task(runtime.startup())
    else:
        async def started(_event):
            await runtime.startup()
        entry.async_on_unload(hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, started))
    return True

async def async_unload_entry(hass, entry):
    from homeassistant.components import frontend
    await entry.runtime_data.control.close()
    frontend.async_remove_panel(hass, "heating-manager")
    entry.runtime_data = None
    return True
