"""HA Heating Manager: preview-only integration."""
from .const import DOMAIN, STORAGE_VERSION

async def async_setup_entry(hass, entry):
    from homeassistant.helpers.storage import Store
    from .model import validate_config
    store = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}")
    config = await store.async_load()
    if config is None:
        config = {"rooms": [], "rules": []}
    validate_config(config)
    entry.runtime_data = {"store": store, "config": config, "preview_only": True}
    return True

async def async_unload_entry(hass, entry):
    return True
