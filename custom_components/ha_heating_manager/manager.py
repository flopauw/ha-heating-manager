"""Local configuration management and read-only state previews."""
import asyncio
from copy import deepcopy
from .model import validate_config
from .preview import preview

class HeatingManager:
    def __init__(self, store, config):
        self._store = store
        self._config = deepcopy(validate_config(config))
        self._lock = asyncio.Lock()

    def configuration(self):
        return deepcopy(self._config)

    async def replace_configuration(self, config):
        candidate = deepcopy(config)
        validate_config(candidate)
        async with self._lock:
            await self._store.async_save(candidate)
            self._config = candidate
        return self.configuration()

    def evaluate(self, states, now):
        return preview(self._config, states, now)

    def referenced_entities(self):
        ids = set()
        for room in self._config["rooms"]:
            for key in ("thermostats", "contacts", "persons"):
                ids.update(room.get(key, []))
            if room.get("sensor"):
                ids.add(room["sensor"])
        return ids
