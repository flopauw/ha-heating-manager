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
    store = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}")
    config = await store.async_load()
    if config is None:
        config = {"rooms": [], "rules": []}
    entry.runtime_data = HeatingManager(store, config)
    runtime = Runtime(hass, entry, entry.runtime_data, sample_preview)
    entry.runtime_data.control = runtime
    await runtime.setup()
    register_api(hass)
    url = "/ha_heating_manager_static/alpha-5/panel.js"
    if not hass.data.get(f"{DOMAIN}_static_registered"):
        await hass.http.async_register_static_paths([
            StaticPathConfig(url, str(Path(__file__).parent / "frontend" / "panel.js"), False)
        ])
        hass.data[f"{DOMAIN}_static_registered"] = True
    await panel_custom.async_register_panel(
        hass, frontend_url_path="heating-manager",
        webcomponent_name="heating-manager-panel-alpha5", module_url=url,
        sidebar_title="Heizungszentrale", sidebar_icon="mdi:radiator",
        require_admin=True, embed_iframe=False,
    )
    @callback
    def sample(_now):
        sample_preview(hass, entry.runtime_data)
    entry.async_on_unload(async_track_time_interval(hass, sample, timedelta(minutes=5)))
    entry.async_on_unload(async_track_time_interval(hass, runtime.tick, timedelta(seconds=30)))
    sample(None)
    return True

async def async_unload_entry(hass, entry):
    from homeassistant.components import frontend
    await entry.runtime_data.control.controller.stop()
    frontend.async_remove_panel(hass, "heating-manager")
    entry.runtime_data = None
    return True
