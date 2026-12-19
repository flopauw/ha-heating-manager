import asyncio
import importlib
import sys
import types
import unittest
from unittest.mock import AsyncMock, patch
from types import SimpleNamespace

class StartupTests(unittest.IsolatedAsyncioTestCase):
    def make(self, active=True):
        states={}
        store=SimpleNamespace(async_load=AsyncMock(return_value={"active":active,"legacy":{"automation.old":"on"}}),async_save=AsyncMock())
        modules={"homeassistant":types.ModuleType("homeassistant"),"homeassistant.helpers":types.ModuleType("homeassistant.helpers"),"homeassistant.helpers.event":SimpleNamespace(async_track_time_interval=lambda *a:None),"homeassistant.helpers.storage":SimpleNamespace(Store=lambda *a:store)}
        with patch.dict(sys.modules,modules):
            module=importlib.import_module("custom_components.ha_heating_manager.runtime")
        hass=SimpleNamespace(loop=asyncio.get_running_loop(),states=SimpleNamespace(get=states.get),services=SimpleNamespace(async_call=AsyncMock()))
        runtime=module.Runtime(hass,SimpleNamespace(entry_id="test"),None,lambda *a:{"rooms":{}})
        return runtime,states,store

    async def test_wait_then_resume(self):
        r,states,store=self.make()
        await r.setup()
        self.assertFalse(r.permitted())
        self.assertFalse(r.controller.enabled)
        r.ready=True
        r.startup_deadline=r.hass.loop.time()+120
        await r.resume()
        self.assertTrue(r.resume_pending)
        self.assertTrue(r.active)
        states["automation.old"]=SimpleNamespace(state="off")
        await r.resume()
        self.assertTrue(r.permitted())
        self.assertTrue(r.controller.enabled)
        store.async_save.assert_not_awaited()

    async def test_fresh_install_stays_inactive(self):
        r,states,store=self.make(False)
        store.async_load.return_value={}
        await r.setup()
        await r.startup()
        self.assertFalse(r.active)
        self.assertFalse(r.permitted())

    async def test_restore_failure_keeps_snapshot(self):
        r,states,store=self.make(False)
        await r.setup()
        r.ready=True
        r.hass.services.async_call.side_effect=RuntimeError("not available")
        await r.rollback()
        self.assertEqual(r.legacy,{"automation.old":"on"})
        self.assertFalse(r.active)
        self.assertIsNotNone(r.recovery_error)
