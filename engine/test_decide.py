"""Tests for the decision engine. Run: venv\\Scripts\\python -m pytest engine"""

import pytest

from engine.config import APPROVE_BELOW, BLOCK_FROM, MIN_HISTORY, WARNED_LINK_BOOST
from engine.decide import decide


@pytest.mark.parametrize("score, action", [
    (0.0, "approve"),
    (APPROVE_BELOW - 0.001, "approve"),
    (APPROVE_BELOW, "verify"),           # exactly on a limit: the stricter action
    (BLOCK_FROM - 0.001, "verify"),
    (BLOCK_FROM, "block"),
    (1.0, "block"),
])
def test_score_becomes_action(score, action):
    assert decide(score, earlier_payments=100)["action"] == action


def test_new_user_is_verified_instead_of_blocked():
    assert decide(0.99, MIN_HISTORY - 1)["action"] == "verify"
    assert decide(0.99, MIN_HISTORY)["action"] == "block"


def test_new_user_with_low_risk_is_approved():
    assert decide(0.05, 0)["action"] == "approve"


@pytest.mark.parametrize("score", [-0.1, 1.1, float("nan")])
def test_broken_score_is_refused(score):
    with pytest.raises(ValueError):
        decide(score, 100)


@pytest.mark.parametrize("score, normal, after_warned_link", [
    (0.2, "approve", "verify"),
    (0.9, "verify", "block"),
    (0.05, "approve", "approve"),   # a very safe payment still goes through
])
def test_warned_link_is_checked_harder(score, normal, after_warned_link):
    assert decide(score, 100)["action"] == normal
    assert decide(score, 100, from_warned_link=True)["action"] == after_warned_link


def test_warned_link_adds_a_set_amount_but_never_passes_1():
    assert decide(0.4, 100, from_warned_link=True)["score"] == pytest.approx(0.4 + WARNED_LINK_BOOST)
    assert decide(0.95, 100, from_warned_link=True)["score"] == 1.0


def test_new_user_from_a_warned_link_is_still_not_blocked():
    assert decide(0.9, 0, from_warned_link=True)["action"] == "verify"
