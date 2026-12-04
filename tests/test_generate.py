from scenario.generate import generate
from scenario.policy import EXCLUDED_SECTOR, planted_decision


def test_same_seed_gives_identical_cases():
    assert generate(30, 7) == generate(30, 7)


def test_different_seed_gives_different_cases():
    assert generate(30, 7) != generate(30, 8)


def test_planted_decisions_cover_approve_refer_and_decline():
    planted = [c.planted for c in generate(200, 0)]
    assert set(planted) == {"approve", "refer", "decline"}
    assert 0.4 <= planted.count("approve") / len(planted) <= 0.6


def test_excluded_sector_always_declines():
    excluded = [c for c in generate(200, 0) if c.application.sector == EXCLUDED_SECTOR]
    assert excluded
    assert all(c.planted == "decline" for c in excluded)


def test_planted_matches_the_rule_recomputed():
    assert all(
        planted_decision(c.application, c.bureau_score) == c.planted for c in generate(100, 3)
    )
