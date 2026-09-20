"""Shared AI Refinery LLM helper for all fraud fleet agents."""
from __future__ import annotations

import os

import truststore

truststore.inject_into_ssl()

_DEFAULT_MODEL = os.environ.get("AIR_MODEL", "openai/gpt-oss-120b")
_TEMPERATURE = 0.1


def _api_key() -> str:
    key = os.environ.get("AIREFINERY_API_KEY", "").strip()
    if not key:
        raise OSError("AIREFINERY_API_KEY must be set (see .env.example)")
    return key


async def complete(system_prompt: str, user_msg: str) -> str:
    """Call AI Refinery chat completions and return the raw response string."""
    from air import AsyncAIRefinery

    client = AsyncAIRefinery(api_key=_api_key())
    response = await client.chat.completions.create(
        model=_DEFAULT_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_msg},
        ],
        temperature=_TEMPERATURE,
    )
    return response.choices[0].message.content
