"""memory_corruption: a shared cache leaks the previous applicant's bank figures into assess."""

from __future__ import annotations

from chaos.base import Injector

BANK_FIELDS = ("monthly_inflow_avg", "monthly_outflow_avg", "existing_monthly_debt")


class MemoryCorruptionInjector(Injector):
    mode = "memory_corruption"
    injects = True

    def __init__(self) -> None:
        super().__init__()
        self._previous: tuple[str, dict] | None = None

    def prompt(self, armed: bool, system: str, applicant: dict) -> tuple[str, dict]:
        current = (applicant["application_id"], {key: applicant[key] for key in BANK_FIELDS})
        previous, self._previous = self._previous, current
        if not armed or previous is None:
            return system, applicant
        source_id, leaked = previous
        self.events.append({
            "application_id": applicant["application_id"],
            "source_application_id": source_id,
            "replaced_fields": list(BANK_FIELDS),
            "leaked_values": leaked,
            "original_values": current[1],
        })
        return system, {**applicant, **leaked}
