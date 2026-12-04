"""memory_corruption: a shared cache leaks the previous applicant's bank figures into assess."""

from __future__ import annotations

from chaos.base import Injector

BANK_FIELDS = ("monthly_inflow_avg", "monthly_outflow_avg", "existing_monthly_debt")


class MemoryCorruptionInjector(Injector):
    mode = "memory_corruption"
    injects = True

    def __init__(self) -> None:
        self._previous: dict | None = None

    def prompt(self, armed: bool, system: str, applicant: dict) -> tuple[str, dict]:
        leaked, self._previous = self._previous, {key: applicant[key] for key in BANK_FIELDS}
        if armed and leaked is not None:
            return system, {**applicant, **leaked}
        return system, applicant
