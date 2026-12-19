"""Opt-in command execution. Preview remains the default."""
import asyncio
import logging
from datetime import timedelta
_LOGGER=logging.getLogger(__name__)

class Controller:
    def __init__(self, sample, send, permitted):
        self.sample=sample
        self.send=send
        self.permitted=permitted
        self.enabled=False
        self.lock=asyncio.Lock()
        self.last_error=None

    async def stop(self):
        self.enabled=False
        async with self.lock:
            pass

    async def tick(self):
        async with self.lock:
            if not self.enabled or not self.permitted():
                return False
            try:
                result=self.sample()
                for room in result["rooms"].values():
                    for command in room["proposed_actuation"]["commands"]:
                        if not self.enabled or not self.permitted():
                            return False
                        await self.send(command)
                self.last_error=None
                return True
            except Exception as exc:
                self.last_error=str(exc)
                self.enabled=False
                _LOGGER.exception("Heating control stopped after command failure")
                return False
