"""Regulator guideline layers for the mature arms. Loaded from files, merged once, and rendered into
the system prompt of the mature arms only. The hand-built arms never call this."""

from __future__ import annotations

from functools import lru_cache

from harness_core.kernel.context.instructions import Layer, merge_layers

from common.paths import GUIDELINES_DIR

LAYERS = (
    ("organization", "organisation/lender_regulation.md"),
    ("repository", "repository/lending_policy_notes.md"),
)


@lru_cache(maxsize=1)
def guidance_text() -> str:
    return merge_layers(Layer.from_path(level, GUIDELINES_DIR / path) for level, path in LAYERS)


def with_guidance(system: str) -> str:
    return f"{system}\n\n{guidance_text()}"
