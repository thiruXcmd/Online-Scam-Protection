"""Tests for "It was me / It wasn't me". Run: venv\\Scripts\\python -m pytest engine"""

from datetime import datetime

import pytest

from engine.blocked import Account, BlockedPayment
from engine.config import CODE_TRIES, FACE_TRIES, PIN_TRIES

NOW = datetime(2026, 12, 22, 14, 0)
PIN = "4821"
WRONG = "not it"


@pytest.fixture
def payment():
    return BlockedPayment(7, Account("old-password", PIN), log=[])


def outcomes(payment):
    return [(row["payment_id"], row["outcome"]) for row in payment.log]


def test_it_was_me_needs_the_code_and_the_pin(payment):
    payment.it_was_me(NOW)
    assert payment.submit(payment.check.code, NOW)["step"] == "pin"
    assert payment.status == "checking" and payment.log == []   # the code alone is not enough
    payment.submit(PIN, NOW)
    assert payment.status == "approved"
    assert outcomes(payment) == [(7, 'Approved after "It was me"')]


def test_wrong_codes_lead_to_a_hold_not_to_the_pin(payment):
    payment.it_was_me(NOW)
    for _ in range(CODE_TRIES):
        payment.submit(WRONG, NOW)
    assert payment.status == "held" and payment.check.on_hold(NOW)
    assert outcomes(payment) == [(7, 'Held after "It was me"')]


def test_right_code_but_wrong_pins_leads_to_a_hold(payment):
    payment.it_was_me(NOW)
    payment.submit(payment.check.code, NOW)
    for _ in range(PIN_TRIES):
        payment.submit(WRONG, NOW)
    assert payment.status == "held"


def test_it_wasnt_me_freezes_the_account(payment):
    payment.it_wasnt_me(NOW)
    assert payment.account.frozen
    assert outcomes(payment) == [(7, "Blocked, account frozen")]
    with pytest.raises(ValueError):
        payment.it_was_me(NOW)


def test_owner_can_freeze_while_a_thief_is_typing(payment):
    payment.it_was_me(NOW)
    payment.submit(payment.check.code, NOW)
    payment.it_wasnt_me(NOW)
    with pytest.raises(ValueError):
        payment.submit(PIN, NOW)
    assert payment.status == "frozen"


def test_freeze_stops_other_blocked_payments_too(payment):
    other = BlockedPayment(8, payment.account, payment.log)
    other.it_was_me(NOW)
    payment.it_wasnt_me(NOW)
    with pytest.raises(ValueError):
        other.submit(other.check.code, NOW)


def test_approved_payment_cannot_be_answered_again(payment):
    payment.it_was_me(NOW)
    payment.submit(payment.check.code, NOW)
    payment.submit(PIN, NOW)
    with pytest.raises(ValueError):
        payment.it_wasnt_me(NOW)


@pytest.mark.parametrize("password, pin", [
    ("old-password", "7306"),   # same password
    ("new-password", PIN),      # same PIN
    ("short", "7306"),
    ("new-password", "12"),
    ("new-password", "abcd"),
])
def test_bad_reset_keeps_the_account_frozen(payment, password, pin):
    payment.it_wasnt_me(NOW)
    with pytest.raises(ValueError):
        payment.account.reset(password, pin)
    assert payment.account.frozen


def test_reset_unfreezes_and_only_the_new_pin_works(payment):
    payment.it_wasnt_me(NOW)
    payment.account.reset("new-password", "7306")
    assert not payment.account.frozen
    later = BlockedPayment(9, payment.account, payment.log)
    later.it_was_me(NOW)
    later.submit(later.check.code, NOW)
    assert later.submit(PIN, NOW)["step"] == "pin"        # the old PIN is refused
    assert later.submit("7306", NOW)["step"] == "passed"


def test_with_a_face_the_face_and_the_code_are_needed(payment):
    payment.it_was_me(NOW, face=True)
    with pytest.raises(ValueError):
        payment.check.skip_face(NOW)
    assert payment.submit_face(True, "", NOW)["step"] == "code"
    assert payment.status == "checking"                         # the face alone is not enough
    payment.submit(payment.check.code, NOW)
    assert payment.status == "approved"


def test_wrong_face_leads_to_a_hold_not_to_the_code(payment):
    payment.it_was_me(NOW, face=True)
    for _ in range(FACE_TRIES):
        payment.submit_face(False, "No match.", NOW)
    assert payment.status == "held" and payment.check.code is None


def test_right_face_but_wrong_codes_leads_to_a_hold(payment):
    payment.it_was_me(NOW, face=True)
    payment.submit_face(True, "", NOW)
    for _ in range(CODE_TRIES):
        payment.submit(WRONG, NOW)
    assert payment.status == "held"
