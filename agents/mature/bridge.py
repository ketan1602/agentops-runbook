"""Adapts the async model call to the kernel loop's synchronous provider seam.

The loop runs on a worker thread. Each model call is handed back to the event loop that owns the
client, so the client and the injector hooks run exactly as they do in the other arms."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Mapping, Sequence
from typing import Any


class ModelBridge:
    def __init__(
        self,
        system: str,
        call: Callable[[list[dict]], Awaitable[str]],
        event_loop: asyncio.AbstractEventLoop,
    ) -> None:
        self._system, self._call, self._event_loop = system, call, event_loop
        self.last_content = ""

    def complete(self, messages: Sequence[Mapping[str, Any]], tools: Sequence[Any]) -> dict:
        wire = [{"role": "system", "content": self._system}]
        wire += [{"role": m["role"], "content": m["content"]} for m in messages]
        future = asyncio.run_coroutine_threadsafe(self._call(wire), self._event_loop)
        self.last_content = future.result()
        return {"content": self.last_content, "tool_calls": [], "usage": {}}
