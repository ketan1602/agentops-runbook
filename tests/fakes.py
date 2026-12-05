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


class SequencedCompletions:
    """Replies in order. The last reply repeats once the list runs out."""

    def __init__(self, replies: list[str]) -> None:
        self._replies = list(replies)
        self.calls: list[list[dict]] = []

    async def create(self, *, model, messages, temperature, max_tokens):
        self.calls.append(messages)
        text = self._replies.pop(0) if len(self._replies) > 1 else self._replies[0]
        message = SimpleNamespace(content=text)
        usage = SimpleNamespace(prompt_tokens=7, completion_tokens=3)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)], usage=usage)


class SequencedClient:
    def __init__(self, replies: list[str]) -> None:
        self.completions = SequencedCompletions(replies)
        self.chat = SimpleNamespace(completions=self.completions)
