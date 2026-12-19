"""Home Assistant execution lifecycle. Activation requires an explicit legacy list."""
from datetime import timedelta
import asyncio
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store
from .controller import Controller

class Runtime:
    def __init__(self,hass,entry,manager,sample):
        self.hass=hass
        self.manager=manager
        self.store=Store(hass,1,"ha_heating_manager.control."+entry.entry_id)
        self.legacy={}
        self.active=False
        self.guard=asyncio.Lock()
        self.pending=None
        self.closed=False
        self.ready=False
        self.resume_pending=False
        self.startup_deadline=None
        self.recovery_error=None
        self.controller=Controller(lambda:sample(hass,manager),self.send,self.permitted)

    def request_tick(self):
        if self.closed or not self.ready or not self.active:
            return
        if self.pending is None:
            self.pending=self.hass.loop.call_later(0.25,self.dispatch_tick)

    def dispatch_tick(self):
        self.pending=None
        if not self.closed:
            self.hass.async_create_task(self.tick())

    async def close(self):
        self.closed=True
        if self.pending is not None:
            self.pending.cancel()
            self.pending=None
        async with self.guard:
            await self.controller.stop()

    def permitted(self):
        return self.ready and not self.resume_pending and self.active and bool(self.legacy) and all(
            (state:=self.hass.states.get(e)) is not None and state.state=="off"
            for e in self.legacy)

    async def send(self,cmd):
        if not self.permitted():
            raise RuntimeError("Legacy interlock")
        if cmd["entity_id"] not in {e for r in self.manager.configuration()["rooms"] for e in r["thermostats"]}:
            raise ValueError("Unconfigured thermostat")
        if cmd["service"] not in ("set_temperature","set_hvac_mode"):
            raise ValueError("Unsupported command")
        await self.hass.services.async_call("climate",cmd["service"],cmd["data"],target={"entity_id":cmd["entity_id"]},blocking=True)

    async def setup(self):
        data=await self.store.async_load() or {}
        self.legacy=data.get("legacy",{})
        self.active=data.get("active",False) is True
        self.controller.enabled=False
        self.resume_pending=bool(self.legacy)
        self.startup_deadline=None

    async def startup(self):
        async with self.guard:
            if self.closed:
                return
            self.ready=True
            self.startup_deadline=self.hass.loop.time()+120
            await self.resume()
        self.request_tick()

    async def resume(self):
        if not self.resume_pending:
            return
        # At startup the scheduler and automation entities may not exist yet.
        states=[self.hass.states.get(e) for e in self.legacy]
        if any(s is None or s.state not in ('on','off') for s in states):
            if self.hass.loop.time()<self.startup_deadline:
                return
            self.recovery_error='Legacy entities not ready; recovery pending'
            return
        if self.active and all(s.state=='off' for s in states):
            self.resume_pending=False
            self.controller.enabled=True
            self.recovery_error=None
        else:
            await self.rollback()

    async def tick(self,_now=None):
        async with self.guard:
            if self.closed or not self.ready:
                return
            if self.resume_pending:
                await self.resume()
                if self.resume_pending:
                    return
            if not self.active:
                if self.legacy:
                    await self.rollback()
                return
            if not self.permitted():
                await self.rollback()
                return
            if not await self.controller.tick():
                await self.rollback()

    async def activate(self,entities):
        async with self.guard:
            if not self.ready:
                raise ValueError('Home Assistant startup not complete')
            if self.active or self.legacy:
                raise ValueError("Existing activation or recovery pending")
            if not entities or any(not e.startswith(("automation.","switch.schedule_")) for e in entities):
                raise ValueError("Explicit legacy heating entities required")
            if not self.manager.configuration()["rooms"]:
                raise ValueError("No rooms")
            snapshot={}
            for e in entities:
                state=self.hass.states.get(e)
                if state is None or state.state not in ("on","off"):
                    raise ValueError("Legacy state unavailable: "+e)
                snapshot[e]=state.state
            self.legacy=snapshot
            await self.store.async_save({"active":False,"legacy":snapshot})
            try:
                for e in snapshot:
                    await self.hass.services.async_call(e.split(".")[0],"turn_off",{"stop_actions":True} if e.startswith("automation.") else {},target={"entity_id":e},blocking=True)
                self.active=True
                self.controller.enabled=True
                if not self.permitted() or not await self.controller.tick():
                    raise RuntimeError("Initial execution failed")
                await self.store.async_save({"active":True,"legacy":snapshot})
            except Exception:
                await self.rollback()
                raise

    async def rollback(self):
        self.active=False
        self.resume_pending=False
        await self.controller.stop()
        await self.store.async_save({"active":False,"legacy":self.legacy})
        errors=[]
        for e,state in self.legacy.items():
            try:
                await self.hass.services.async_call(e.split('.')[0],'turn_'+state,{'stop_actions':True} if e.startswith('automation.') and state=='off' else {},target={'entity_id':e},blocking=True)
                actual=self.hass.states.get(e)
                if actual is None or actual.state!=state:
                    errors.append(e)
            except Exception:
                errors.append(e)
        if errors:
            self.recovery_error='Legacy restore pending: '+', '.join(errors)
            return
        self.legacy={}
        self.recovery_error=None
        await self.store.async_save({"active":False,"legacy":{}})

    async def disable(self):
        async with self.guard:
            await self.rollback()

    def status(self):
        return {"active":self.active,"interlock":self.permitted(),"legacy":self.legacy,"error":self.recovery_error or self.controller.last_error,"starting":not self.ready or self.resume_pending}
