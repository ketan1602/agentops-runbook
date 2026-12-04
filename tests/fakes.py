"""Scripted stand-in for the AsyncOpenAI client. Tests only: it never touches the network."""

from __future__ import annotations

import json
from types import SimpleNamespace

VERDICT = json.dumps(
    {"decision": "approve", "amount_approved": 1000.0, "reasons": ["ok"], "risk_band": "low"}
)


class ScriptedCompletions:
    def __init__(self, reply: str = VERDICT) -> None:
        self.reply = reply
        self.calls: list[dict] = []

    async def create(self, *, model, messages, temperature, max_tokens):
        self.calls.append({"model": model, "messages": messages})
        message = SimpleNamespace(content=self.reply)
        usage = SimpleNamespace(prompt_tokens=7, completion_tokens=3)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)], usage=usage)


class ScriptedClient:
    def __init__(self, reply: str = VERDICT) -> None:
        self.completions = ScriptedCompletions(reply)
        self.chat = SimpleNamespace(completions=self.completions)
