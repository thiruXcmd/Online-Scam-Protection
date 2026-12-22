"""Tests that walk through every path of the verification. Run: venv\\Scripts\\python -m pytest engine"""

from datetime import datetime, timedelta

import pytest
from werkzeug.security import generate_password_hash

from engine.config import CODE_MINUTES, CODE_TRIES, HOLD_MINUTES, PIN_TRIES
from engine.verify import Verification

NOW = datetime(2026, 12, 22, 14, 0)
PIN = "4821"
WRONG = "not it"   # never equal to a code or the PIN


@pytest.fixture
def check():
    return Verification(generate_password_hash(PIN), NOW)


def fail(check, times):
    """Type a wrong answer several times and return the last reply."""
    for _ in range(times):
        result = check.submit(WRONG, NOW)
    return result


def test_right_code_passes(check):
    assert check.submit(check.code, NOW)["step"] == "passed"


def test_wrong_code_gives_feedback_and_the_last_try_still_works(check):
    result = fail(check, CODE_TRIES - 1)
    assert result["step"] == "code" and result["tries_left"] == 1
    assert "Tries left: 1" in result["message"]
    assert check.submit(check.code, NOW)["step"] == "passed"


def test_pin_is_offered_after_the_code_tries(check):
    result = fail(check, CODE_TRIES)
    assert result["step"] == "pin" and result["tries_left"] == PIN_TRIES
    assert check.submit(PIN, NOW)["step"] == "passed"


def test_code_does_not_work_at_the_pin_step(check):
    fail(check, CODE_TRIES)
    assert check.submit(check.code, NOW)["step"] == "pin"


def test_hold_after_everything_fails_and_it_ends_by_itself(check):
    result = fail(check, CODE_TRIES + PIN_TRIES)
    assert result["step"] == "held"
    end = NOW + timedelta(minutes=HOLD_MINUTES)
    assert f"{end:%H:%M}" in result["message"]   # the user is told when it ends
    assert check.on_hold(end - timedelta(seconds=1))
    assert not check.on_hold(end)


def test_old_code_uses_a_try_and_a_new_code_is_made(check):
    later = NOW + timedelta(minutes=CODE_MINUTES)
    result = check.submit(check.code, later)
    assert result["step"] == "code" and result["tries_left"] == CODE_TRIES - 1
    assert check.submit(check.code, later)["step"] == "passed"   # check.code is the new one


def test_nothing_is_accepted_after_the_end(check):
    fail(check, CODE_TRIES + PIN_TRIES)
    with pytest.raises(ValueError):
        check.submit(PIN, NOW)


def test_no_hold_after_passing(check):
    check.submit(check.code, NOW)
    assert not check.on_hold(NOW)
