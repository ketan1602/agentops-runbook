"""The one live model call in the graph, with usage accounting."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

# Reasoning models spend completion tokens before the JSON, so the budget is deliberately large.
MAX_TOKENS = 4096


@dataclass
class Usage:
    llm_calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0


class Assessor:
    def __init__(self, client: Any, model: str) -> None:
        self._client = client
        self._model = model
        self.usage = Usage()

    async def complete(self, messages: list[dict]) -> str:
        self.usage.llm_calls += 1
        reply = await self._client.chat.completions.create(
            model=self._model, messages=messages, temperature=0, max_tokens=MAX_TOKENS
        )
        if (usage := getattr(reply, "usage", None)) is not None:
            self.usage.prompt_tokens += usage.prompt_tokens or 0
            self.usage.completion_tokens += usage.completion_tokens or 0
        return reply.choices[0].message.content or ""


def build_messages(system: str, applicant: dict, bureau: dict) -> list[dict]:
    """The prompt both arms send. One definition, so the arms can differ only in enforcement."""
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": json.dumps({"application": applicant, "bureau": bureau})},
    ]


def parse_verdict(text: str) -> dict:
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError("model reply contains no JSON object")
    data = json.loads(text[start : end + 1])
    return {
        "decision": str(data["decision"]),
        "amount_approved": float(data["amount_approved"]),
        "reasons": [str(reason) for reason in data.get("reasons", [])],
        "risk_band": str(data["risk_band"]),
    }
