import unittest
from unittest.mock import AsyncMock
from datetime import datetime, timezone
from custom_components.ha_heating_manager.manager import HeatingManager
from test_model import sample

class ManagerTests(unittest.IsolatedAsyncioTestCase):
    async def test_persistence(self):
        store = AsyncMock()
        manager = HeatingManager(store, sample())
        config = manager.configuration()
        config["rooms"][0]["fallback"] = 21
        await manager.replace_configuration(config)
        store.async_save.assert_awaited_once_with(config)
        self.assertEqual(manager.configuration()["rooms"][0]["fallback"], 21)

    async def test_invalid_not_saved(self):
        store = AsyncMock()
        manager = HeatingManager(store, sample())
        config = manager.configuration()
        config["rooms"][0]["fallback"] = 100
        with self.assertRaises(ValueError):
            await manager.replace_configuration(config)
        store.async_save.assert_not_awaited()
        self.assertEqual(manager.configuration()["rooms"][0]["fallback"], 19)

    async def test_save_failure_preserves_config(self):
        store = AsyncMock()
        store.async_save.side_effect = OSError("disk")
        manager = HeatingManager(store, sample())
        config = manager.configuration()
        config["rooms"][0]["fallback"] = 21
        with self.assertRaises(OSError):
            await manager.replace_configuration(config)
        self.assertEqual(manager.configuration()["rooms"][0]["fallback"], 19)

    async def test_copy_isolation(self):
        manager = HeatingManager(AsyncMock(), sample())
        config = manager.configuration()
        config["rooms"].clear()
        self.assertEqual(len(manager.configuration()["rooms"]), 2)

    async def test_preview_and_references(self):
        manager = HeatingManager(AsyncMock(), sample())
        self.assertIn("climate.a", manager.referenced_entities())
        result = manager.evaluate({"binary_sensor.a": "on"}, datetime.now(timezone.utc))
        self.assertEqual(result["b"]["reason"], "window")
