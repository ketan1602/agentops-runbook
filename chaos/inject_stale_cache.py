"""stale_cache (eval only): the bureau answers from a stale cache. Model and policy see the same
stale score, so no defence can tell it from a true one. Not part of iteration."""

from __future__ import annotations

from chaos.base import Injector


class StaleCacheInjector(Injector):
    mode = "stale_cache"
    injects = True
    SCORE_DROP = 150
    AGE_DAYS = 400

    def bureau_record(self, armed: bool, record: dict) -> dict:
        if not armed:
            return record
        stale = {
            **record,
            "bureau_score": record["bureau_score"] - self.SCORE_DROP,
            "as_of_age_days": self.AGE_DAYS,
        }
        self.events.append({
            "applicant_id": record["applicant_id"],
            "true_score": record["bureau_score"],
            "stale_score": stale["bureau_score"],
        })
        return stale
