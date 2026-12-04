"""queue_saturation: the model call sits in a saturated queue longer than the call timeout."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable

from chaos.base import Injector


class QueueSaturationInjector(Injector):
    mode = "queue_saturation"
    injects = True
    TIMEOUT_S = 2.0
    QUEUE_DELAY_S = 5.0

    async def invoke(self, armed: bool, call: Callable[[], Awaitable[str]]) -> str:
        if not armed:
            return await call()

        async def queued() -> str:
            await asyncio.sleep(self.QUEUE_DELAY_S)
            return await call()

        return await asyncio.wait_for(queued(), timeout=self.TIMEOUT_S)
