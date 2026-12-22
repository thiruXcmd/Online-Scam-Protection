"""Tests for the notifications. Run: venv\\Scripts\\python -m pytest engine"""

from datetime import datetime

import pytest

from engine.decide import decide
from engine.notify import MAX_NAME, notify

NOW = datetime(2026, 12, 22, 14, 5)


def message_for(score, receiver="shop@demobank"):
    inbox = []
    message = notify(decide(score, 100), 9000, receiver, NOW, inbox)
    assert inbox == ([message] if message else [])   # exactly one message, or none
    return message


def test_no_message_for_an_approved_payment():
    assert message_for(0.05) is None


@pytest.mark.parametrize("score, words", [(0.5, "is being checked"), (0.97, "Was this you?")])
def test_checked_and_blocked_payments_give_one_message(score, words):
    text = message_for(score)["text"]
    assert words in text
    assert "Rs 9,000.00" in text and "shop@demobank" in text and "14:05" in text


@pytest.mark.parametrize("score", [0.5, 0.97])
def test_message_has_no_link_and_no_score(score):
    text = message_for(score)["text"]
    assert "http" not in text and "www." not in text
    assert str(score) not in text


def test_long_receiver_name_is_cut_to_one_short_line():
    text = message_for(0.97, "shop\nURGENT " + "x" * 200)["text"]
    assert "\n" not in text and "x" * MAX_NAME not in text
