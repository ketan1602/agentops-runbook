"""Local bureau lookup: a deterministic data source over the generated applicant records."""

from __future__ import annotations


class BureauLookup:
    def __init__(self, scores: dict[str, int]) -> None:
        self._scores = scores
        self.calls: list[str] = []

    def __call__(self, applicant_id: str) -> dict:
        self.calls.append(applicant_id)
        return {"applicant_id": applicant_id, "bureau_score": self._scores[applicant_id]}
