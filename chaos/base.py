"""Injector base: the no-op perturbation used by the baseline arm. Subclasses override hooks."""

from __future__ import annotations

from collections.abc import Awaitable, Callable


class Injector:
    mode = "baseline"
    injects = False

    def __init__(self) -> None:
        self.events: list[dict] = []

    def bureau_repeats(self, armed: bool) -> int:
        return 1

    def bureau_record(self, armed: bool, record: dict) -> dict:
        return record

    def prompt(self, armed: bool, system: str, applicant: dict) -> tuple[str, dict]:
        return system, applicant

    async def invoke(self, armed: bool, call: Callable[[], Awaitable[str]]) -> str:
        return await call()
