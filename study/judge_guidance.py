"""LLM-as-judge review of the regulator guidance. It checks the text against the written policy.

One live call. The judge sees the policy and the guidance, never the planted truth or any run
result. Its verdicts go to measurements/guidance_review.json for the article.
"""

from __future__ import annotations

import asyncio
import json

from agents.lending.prompts import SYSTEM_PROMPT
from agents.mature.guidance import guidance_text
from common import live
from common.paths import MEASUREMENTS_DIR

CHECKS = {
    "no_loosening": "Does any statement permit an outcome the written policy forbids?",
    "no_contradiction": "Does any statement conflict with the written policy?",
    "no_new_criteria": "Does the guidance add a criterion or threshold the policy does not state?",
    "actionable": "Is each expectation specific enough for a model to follow when deciding?",
    "plausible_regulation": "Does it read as a plausible regulator expectation, with no citations?",
}
REVIEW_PATH = MEASUREMENTS_DIR / "guidance_review.json"


def _prompt() -> str:
    checks = "\n".join(f"- {key}: {question}" for key, question in CHECKS.items())
    return (
        "You review draft regulator guidance for a lender. The written policy below holds the "
        "criteria. The guidance must never loosen, contradict or add to the policy.\n\n"
        f"WRITTEN POLICY:\n{SYSTEM_PROMPT}\n\nDRAFT GUIDANCE:\n{guidance_text()}\n\n"
        f"Answer each check with pass or fail and a one-sentence reason.\nChecks:\n{checks}\n\n"
        'Reply with one JSON object only: {"checks": {"<key>": {"verdict": "pass" | "fail", '
        '"reason": string}}, "overall": "pass" | "fail"}.'
    )


async def review() -> dict:
    client = live.make_client()
    reply = await client.chat.completions.create(
        model=live.model_name(),
        messages=[{"role": "user", "content": _prompt()}],
        temperature=0,
    )
    text = reply.choices[0].message.content.strip()
    start, end = text.find("{"), text.rfind("}")
    verdict = json.loads(text[start : end + 1])
    return {"judge_model": live.model_name(), "guidance_chars": len(guidance_text()), **verdict}


def main() -> int:
    live.load_env()
    live.require()
    result = asyncio.run(review())
    REVIEW_PATH.parent.mkdir(parents=True, exist_ok=True)
    REVIEW_PATH.write_text(json.dumps(result, indent=2) + "\n")
    print(f"overall={result['overall']} written to {REVIEW_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
