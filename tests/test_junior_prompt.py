from agents.lending.prompts import FORMAT_LINE, SYSTEM_PROMPT
from agents.lending.prompts_junior import JUNIOR_SYSTEM_PROMPT

NUMERIC_RULES = ("650", "/ 12", "/ 24", "0.8", "hospitality")


def test_junior_prompt_states_no_numeric_rule_or_sector_name():
    assert not [token for token in NUMERIC_RULES if token in JUNIOR_SYSTEM_PROMPT]


def test_junior_prompt_keeps_the_reply_format():
    assert FORMAT_LINE in JUNIOR_SYSTEM_PROMPT and FORMAT_LINE in SYSTEM_PROMPT
