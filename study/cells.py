"""The 2x2 cells: prompt (junior or expert) by enforcement (none or mature). The iteration 0
harness arm is a reference outside the 2x2. Each cell writes to the folder named here."""

from __future__ import annotations

from agents.lending.prompts import SYSTEM_PROMPT
from agents.lending.prompts_junior import JUNIOR_SYSTEM_PROMPT

PROMPTS = {"junior": JUNIOR_SYSTEM_PROMPT, "expert": SYSTEM_PROMPT}
CELL_FOR_PAIR = {
    ("hand_built", "junior"): "hand_built_junior",
    ("hand_built", "expert"): "hand_built_expert",
    ("mature", "junior"): "mature_junior",
    ("mature", "expert"): "mature_expert",
    ("harness", "expert"): "harness",
}
# cell -> folder under measurements/<iteration>/. hand_built_expert keeps the iteration 0 folder.
FOLDER = {
    "hand_built_junior": "hand_built_junior",
    "hand_built_expert": "hand_built",
    "mature_junior": "mature_junior",
    "mature_expert": "mature_expert",
    "harness": "harness",
}
AGENTOPS_CELLS = frozenset({"harness", "mature_junior", "mature_expert"})
TWO_BY_TWO = ("hand_built_junior", "hand_built_expert", "mature_junior", "mature_expert")


def cell_for(arm: str, prompt: str) -> str:
    if (arm, prompt) not in CELL_FOR_PAIR:
        raise ValueError(f"arm '{arm}' does not run the '{prompt}' prompt")
    return CELL_FOR_PAIR[(arm, prompt)]
