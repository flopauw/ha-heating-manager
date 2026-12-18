"""HA Heating Manager: preview-only integration."""
from .const import DOMAIN, STORAGE_VERSION

async def async_setup_entry(hass, entry):
    from homeassistant.helpers.storage import Store
    from .manager import HeatingManager
    from .websocket import register_api
    store = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}")
    config = await store.async_load()
    if config is None:
        config = {"rooms": [], "rules": []}
    entry.runtime_data = HeatingManager(store, config)
    register_api(hass)
    return True

async def async_unload_entry(hass, entry):
    entry.runtime_data = None
    return True
