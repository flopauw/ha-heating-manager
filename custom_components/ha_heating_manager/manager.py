"""Local configuration management and read-only state previews."""
import asyncio
from copy import deepcopy
from .model import validate_config
from .preview import preview
from .history import PreviewHistory

class HeatingManager:
    def __init__(self, store, config):
        self._store = store
        self._config = deepcopy(validate_config(config))
        self._lock = asyncio.Lock()
        self.history = PreviewHistory()

    def configuration(self):
        return deepcopy(self._config)

    async def replace_configuration(self, config):
        candidate = deepcopy(config)
        validate_config(candidate)
        async with self._lock:
            await self._store.async_save(candidate)
            self._config = candidate
        return self.configuration()

    def evaluate(self, states, now, readings=None):
        result = preview(self._config, states, now, readings)
        self.history.record(now, result)
        return result

    async def set_hold(self, room_id, now, kind, value=None, minutes=60, override=False):
        from .operating import new_hold
        async with self._lock:
            candidate = self.configuration()
            room = next((r for r in candidate["rooms"] if r["id"] == room_id), None)
            if room is None:
                raise ValueError("Room not found")
            if kind == "auto":
                room.pop("hold", None)
            else:
                room["hold"] = new_hold(room, now, kind, value, minutes, override)
            validate_config(candidate)
            await self._store.async_save(candidate)
            self._config = candidate
        return self.configuration()

    def referenced_entities(self):
        ids = set()
        for room in self._config["rooms"]:
            for key in ("thermostats", "contacts", "persons"):
                ids.update(room.get(key, []))
            if room.get("sensor"):
                ids.add(room["sensor"])
        return ids
