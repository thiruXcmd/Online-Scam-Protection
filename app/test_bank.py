"""Tests for the payment endpoints. Run: venv\\Scripts\\python -m pytest app

Most tests use a pretend score, so they do not depend on the trained model or the time of day.
"""

import re
from datetime import datetime, timedelta

import pytest

from app import server
from app.bank import PIN, START_BALANCE, DemoBank
from app.decision_log import DecisionLog
from engine.config import CODE_TRIES, HOLD_MINUTES, PIN_TRIES

HEADERS = {"X-Demo": "1"}
APPROVE, VERIFY, BLOCK = 0.05, 0.5, 0.99


@pytest.fixture
def risk():
    """The score the pretend model gives. A test can change it."""
    return {"score": APPROVE}


@pytest.fixture
def bank(monkeypatch, risk, tmp_path):
    fresh = DemoBank(datetime.now(), DecisionLog(tmp_path / "log.db"), score=lambda payment, history, home: risk["score"],
                     scan=lambda url: {"action": "warn" if "bad" in url else "open"})
    monkeypatch.setattr(server, "bank", fresh)
    return fresh


def post(path, status=200, **data):
    reply = server.app.test_client().post(f"/api/{path}", json=data, headers=HEADERS)
    assert reply.status_code == status, reply.get_json()
    return reply.get_json()


def pay(status=200, **extra):
    return post("decide", status, **{"amount": 1000, "receiver": "shop", "device": "my-phone",
                                     "city": "Chennai", **extra})


def sms_code(reply):
    return re.search(r"code is (\d{6})", reply["inbox"][-1]["text"]).group(1)


def test_low_risk_is_approved_and_money_moves(bank):
    reply = pay()
    assert reply["status"] == "approved" and reply["balance"] == START_BALANCE - 1000


def test_medium_risk_needs_the_code(bank, risk):
    risk["score"] = VERIFY
    reply = pay()
    assert reply["status"] == "waiting" and reply["step"] == "code" and reply["balance"] == START_BALANCE
    done = post("verify", id=reply["id"], answer=sms_code(reply))
    assert done["status"] == "approved" and done["balance"] == START_BALANCE - 1000


def test_failing_everything_holds_the_user(bank, risk):
    risk["score"] = VERIFY
    payment_id = pay()["id"]
    for _ in range(CODE_TRIES + PIN_TRIES):
        reply = post("verify", id=payment_id, answer="wrong")
    assert reply["status"] == "held" and reply["balance"] == START_BALANCE
    risk["score"] = APPROVE
    assert "on hold" in pay(status=400)["message"]              # not even a safe payment
    bank.held_until -= timedelta(minutes=HOLD_MINUTES)          # pretend the time has passed
    assert pay()["status"] == "approved"


def test_blocked_it_was_me_needs_code_and_pin(bank, risk):
    risk["score"] = BLOCK
    reply = pay()
    assert reply["action"] == "block" and reply["step"] is None
    post("verify", 400, id=reply["id"], answer="123456")        # must press "It was me" first
    reply = post("it-was-me", id=reply["id"])
    reply = post("verify", id=reply["id"], answer=sms_code(reply))
    assert reply["step"] == "pin" and reply["status"] == "waiting"
    assert post("verify", id=reply["id"], answer=PIN)["status"] == "approved"
    counts = server.app.test_client().get("/api/dashboard").get_json()["counts"]
    assert counts["false_positives"] == 1


def test_it_wasnt_me_freezes_until_the_reset(bank, risk):
    risk["score"] = BLOCK
    assert post("it-wasnt-me", id=pay()["id"])["status"] == "frozen"
    risk["score"] = APPROVE
    assert "frozen" in pay(status=400)["message"]
    post("reset-account", 400, password="new-password", pin=PIN)   # the old PIN is refused
    post("reset-account", password="new-password", pin="7306")
    assert pay()["status"] == "approved"


def test_cancel_is_free_but_not_after_a_wrong_answer(bank, risk):
    risk["score"] = VERIFY
    assert post("cancel", id=pay()["id"])["status"] == "cancelled"
    payment_id = pay()["id"]
    post("verify", id=payment_id, answer="wrong")
    assert post("cancel", id=payment_id)["status"] == "held"
    pay(status=400)


def test_no_second_payment_while_one_is_waiting(bank, risk):
    risk["score"] = VERIFY
    pay()
    assert "waiting" in pay(status=400)["message"]


def test_a_finished_payment_cannot_be_answered(bank):
    payment_id = pay()["id"]
    for path in ("verify", "it-was-me", "it-wasnt-me", "cancel"):
        post(path, 400, id=payment_id)


def test_warned_link_raises_the_risk(bank, risk):
    risk["score"] = 0.2
    assert pay(openedLink="http://good.example")["action"] == "approve"
    reply = pay(openedLink="http://bad.example")
    assert reply["action"] == "verify" and reply["risk"] == 0.4 and reply["link"] == "warn"


@pytest.mark.parametrize("wrong", [
    {"amount": 0}, {"amount": -5}, {"amount": "nan"}, {"amount": "abc"}, {"amount": START_BALANCE + 1},
    {"receiver": "  "}, {"city": "Atlantis"},
])
def test_bad_payment_is_refused(bank, wrong):
    pay(status=400, **wrong)
    assert bank.log.all() == [] and bank.balance == START_BALANCE


def test_payment_works_without_location(bank):
    assert pay(city=None)["status"] == "approved"


def test_dashboard_lists_payments_but_no_secrets(bank, risk):
    risk["score"] = VERIFY
    pay()
    data = server.app.test_client().get("/api/dashboard").get_json()
    assert data["counts"]["payments"] == 1 and data["counts"]["waiting"] == 1
    assert data["open_payment"]["id"] == 1 and data["open_payment"]["step"] == "code"
    assert bank.check.code not in str(data) and "pin" not in str(data).lower()


def test_reload_continues_at_the_same_step(bank, risk):
    def waiting():
        return server.app.test_client().get("/api/dashboard").get_json()["open_payment"]

    assert waiting() is None
    risk["score"] = BLOCK
    payment_id = pay()["id"]
    assert waiting()["step"] is None                            # still at "was this you?"
    reply = post("it-was-me", id=payment_id)
    post("verify", id=payment_id, answer=sms_code(reply))
    assert waiting()["step"] == "pin"


def test_real_model_and_scanner_give_an_answer(monkeypatch, tmp_path):
    monkeypatch.setattr(server, "bank", DemoBank(datetime.now(), DecisionLog(tmp_path / "log.db")))
    reply = pay(openedLink="http://192.0.2.10/demobank-login")
    assert 0 <= reply["risk"] <= 1 and reply["link"] in ("open", "warn", "block")


def day(offset):
    return (datetime.now() + timedelta(days=offset)).date().isoformat()


@pytest.mark.parametrize("first, last, active", [(0, 0, True), (-3, 2, True), (1, 5, False)])
def test_travel_mode_only_counts_on_the_chosen_days(bank, first, last, active):
    assert post("travel-mode", **{"from": day(first), "to": day(last)})["active"] is active
    pay(city="Delhi", travelMode=not active)                    # what the app claims is ignored
    assert bank.log.all()[0]["travel_mode"] == int(active)


def test_travel_mode_ends_by_itself_and_can_be_turned_off(bank):
    post("travel-mode", **{"from": day(0), "to": day(1)})
    assert bank.travelling(datetime.now() + timedelta(days=1))
    assert not bank.travelling(datetime.now() + timedelta(days=2))
    assert post("travel-mode")["from"] is None and not bank.travelling(datetime.now())


@pytest.mark.parametrize("first, last", [(5, 1), (-5, -1), (0, 60)])
def test_wrong_travel_dates_are_refused(bank, first, last):
    post("travel-mode", 400, **{"from": day(first), "to": day(last)})
    post("travel-mode", 400, **{"from": day(0), "to": "tomorrow"})
    assert bank.trip is None
