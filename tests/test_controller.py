import unittest
from unittest.mock import AsyncMock
from custom_components.ha_heating_manager.controller import Controller
from custom_components.ha_heating_manager.regulation import compensated_target

class ControllerTests(unittest.IsolatedAsyncioTestCase):
    def make(self):
        self.send=AsyncMock()
        self.allowed=True
        return Controller(lambda:{"rooms":{"a":{"proposed_actuation":{"commands":[{"entity_id":"climate.a"}]}}}},self.send,lambda:self.allowed)
    async def test_default_preview(self):
        c=self.make()
        self.assertFalse(await c.tick())
        self.send.assert_not_awaited()
    async def test_enabled(self):
        c=self.make();c.enabled=True
        self.assertTrue(await c.tick())
        self.send.assert_awaited_once()
    async def test_interlock(self):
        c=self.make();c.enabled=True;self.allowed=False
        self.assertFalse(await c.tick())
        self.send.assert_not_awaited()
    async def test_stop(self):
        c=self.make();c.enabled=True;await c.stop()
        self.assertFalse(await c.tick())
    async def test_failure(self):
        c=self.make();c.enabled=True;self.send.side_effect=RuntimeError("test")
        self.assertFalse(await c.tick());self.assertFalse(c.enabled)
    def test_compensation(self):
        self.assertEqual(compensated_target(20,17,19,5,35),22)
        self.assertEqual(compensated_target(20,17,30,5,35),23)
        self.assertEqual(compensated_target(20,22,19,5,35),17)
        self.assertEqual(compensated_target(20,17,None,5,35),20)
