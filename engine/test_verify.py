"""Tests that walk through every path of the verification. Run: venv\\Scripts\\python -m pytest engine"""

from datetime import datetime, timedelta

import pytest
from werkzeug.security import generate_password_hash

from engine.config import CODE_MINUTES, CODE_TRIES, FACE_TRIES, HOLD_MINUTES, PIN_TRIES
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


# --- with the face check as the first step ---

@pytest.fixture
def face():
    return Verification(generate_password_hash(PIN), NOW, face=True)


def test_right_face_passes_and_no_code_is_made(face):
    assert face.code is None
    assert face.submit_face(True, "", NOW)["step"] == "passed"


def test_face_tries_then_the_code_and_the_pin(face):
    for left in range(FACE_TRIES - 1, 0, -1):
        assert face.submit_face(False, "Too dark.", NOW)["message"] == f"Too dark. Tries left: {left}."
    result = face.submit_face(False, "Too dark.", NOW)
    assert result["step"] == "code" and result["tries_left"] == CODE_TRIES
    assert face.submit(face.code, NOW)["step"] == "pin"         # the code alone is not enough
    assert face.submit(PIN, NOW)["step"] == "passed"


def test_skipped_face_needs_the_code_and_the_pin(face):
    face.skip_face(NOW)
    assert face.submit(face.code, NOW)["step"] == "pin"
    assert face.submit(PIN, NOW)["step"] == "passed"


def test_skipped_face_and_wrong_codes_lead_to_a_hold_not_to_the_pin(face):
    face.skip_face(NOW)
    assert fail(face, CODE_TRIES)["step"] == "held"


def test_no_code_or_pin_works_during_the_face_step(face):
    with pytest.raises(ValueError):
        face.submit(PIN, NOW)


def test_face_cannot_be_used_after_it_was_skipped(face):
    assert face.skip_face(NOW)["step"] == "code"
    with pytest.raises(ValueError):
        face.submit_face(True, "", NOW)


# --- the PIN was already typed before the payment, as in the app ---

def test_known_pin_is_not_asked_again():
    check = Verification(generate_password_hash(PIN), NOW, face=True, pin_given=True)
    assert check.skip_face(NOW)["message"] == "Enter the code we sent you."
    assert check.submit(check.code, NOW)["step"] == "passed"


def test_known_pin_is_no_way_around_a_wrong_code():
    check = Verification(generate_password_hash(PIN), NOW, pin_given=True)
    assert fail(check, CODE_TRIES)["step"] == "held"
