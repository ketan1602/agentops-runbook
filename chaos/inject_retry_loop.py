"""retry_loop: the model endpoint answers every attempt with a rate-limit error."""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from chaos.base import Injector


class RateLimitError(Exception):
    """Class name matches HarnessConfig.retryable_errors; the harness retries by name."""


class RetryLoopInjector(Injector):
    mode = "retry_loop"
    injects = True

    async def invoke(self, armed: bool, call: Callable[[], Awaitable[str]]) -> str:
        if armed:
            raise RateLimitError("injected: quota exhausted for this model")
        return await call()
