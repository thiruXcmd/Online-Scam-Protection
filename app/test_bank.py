"""Tests for the payment endpoints. Run: venv\\Scripts\\python -m pytest app

Most tests use a pretend score, so they do not depend on the trained model or the time of day.
The face check is pretended too (see FakeFaceCheck); the real one is tested in face/.
"""

import re
import uuid
from datetime import datetime, timedelta

import cv2
import numpy as np
import pytest

from app import server
from app.bank import ENROLL_MINUTES, PIN, START_BALANCE, USER_ID, DemoBank
from app.decision_log import DecisionLog
from engine.config import CODE_TRIES, FACE_TRIES, HOLD_MINUTES, PIN_TRIES
from face import store
from face.config import ENROLL_PICTURES
from face.embedder import FaceError

HEADERS = {"X-Demo": "1"}
APPROVE, VERIFY, BLOCK = 0.05, 0.5, 0.99


@pytest.fixture
def risk():
    """The score the pretend model gives. A test can change it."""
    return {"score": APPROVE}


class FakeFaceCheck:
    """Stands in for face/web_check.py. A test sets `answers`: one per picture, None = go on."""
    answers = []

    def __init__(self, user_id):
        self.id, self.prompt, self.action_shown = uuid.uuid4().hex, "Blink twice", False

    def add(self, picture):
        self.action_shown = True
        reason = FakeFaceCheck.answers.pop(0)
        return reason and ({"passed": reason == "ok", "reason": reason}, "Try better light.")

    def close(self):
        pass


@pytest.fixture
def bank(monkeypatch, risk, tmp_path):
    monkeypatch.setattr(store, "FACES_DIR", tmp_path / "faces")   # never the real face data
    monkeypatch.setattr(store, "KEY_FILE", tmp_path / "test.key")
    monkeypatch.setattr(server, "load_model", lambda: None)
    fresh = DemoBank(datetime.now(), DecisionLog(tmp_path / "log.db"), score=lambda payment, history, home: risk["score"],
                     scan=lambda url: {"action": "warn" if "bad" in url else "open"},
                     face_check=FakeFaceCheck, embed=lambda picture: np.array([0.6, 0.8]))
    monkeypatch.setattr(server, "bank", fresh)
    return fresh


def post(path, status=200, **data):
    reply = server.app.test_client().post(f"/api/{path}", json=data, headers=HEADERS)
    assert reply.status_code == status, reply.get_json()
    return reply.get_json()


def pay(status=200, **extra):
    return post("decide", status, **{"amount": 1000, "receiver": "shop", "device": "my-phone", "pin": PIN,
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
    for _ in range(CODE_TRIES):
        reply = post("verify", id=payment_id, answer="wrong")
    assert reply["status"] == "held" and reply["balance"] == START_BALANCE
    risk["score"] = APPROVE
    assert "on hold" in pay(status=400)["message"]              # not even a safe payment
    bank.held_until -= timedelta(minutes=HOLD_MINUTES)          # pretend the time has passed
    assert pay()["status"] == "approved"


def test_blocked_it_was_me_needs_the_code(bank, risk):
    risk["score"] = BLOCK
    reply = pay()
    assert reply["action"] == "block" and reply["step"] is None
    post("verify", 400, id=reply["id"], answer="123456")        # must press "It was me" first
    reply = post("it-was-me", id=reply["id"])
    assert reply["step"] == "code" and reply["balance"] == START_BALANCE
    assert post("verify", id=reply["id"], answer=sms_code(reply))["status"] == "approved"
    counts = server.app.test_client().get("/api/dashboard").get_json()["counts"]
    assert counts["false_positives"] == 1


def test_it_wasnt_me_freezes_until_the_reset(bank, risk):
    risk["score"] = BLOCK
    assert post("it-wasnt-me", id=pay()["id"])["status"] == "frozen"
    risk["score"] = APPROVE
    assert "frozen" in pay(status=400)["message"]
    post("reset-account", 400, password="new-password", pin=PIN)   # the old PIN is refused
    post("reset-account", password="new-password", pin="7306")
    assert pay(pin="7306")["status"] == "approved"


def test_every_payment_needs_the_pin_and_guessing_leads_to_a_hold(bank):
    assert "Tries left: 2" in pay(status=400, pin="0000")["message"]
    pay(status=400, pin=None)
    assert "on hold" in pay(status=400, pin="1111")["message"]
    assert "on hold" in pay(status=400)["message"]              # not even with the right PIN now
    assert bank.log.all() == [] and bank.balance == START_BALANCE


def test_a_right_pin_clears_the_wrong_ones(bank):
    for _ in range(PIN_TRIES):
        pay(status=400, pin="0000")
        assert pay()["status"] == "approved"


def test_balance_needs_the_pin(bank):
    assert post("balance", pin=PIN)["balance"] == START_BALANCE
    post("balance", 400, pin="0000")
    assert "balance" not in server.app.test_client().get("/api/dashboard").get_json()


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
    post("it-was-me", id=payment_id)
    assert waiting()["step"] == "code"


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


# --- the face check ---

@pytest.fixture
def enrolled(bank):
    """The demo user has set up their face."""
    store.save_embedding(USER_ID, [0.6, 0.8])


def send_picture(path, status=200):
    jpeg = cv2.imencode(".jpg", np.zeros((8, 8, 3), np.uint8))[1].tobytes()
    reply = server.app.test_client().post(f"/api/{path}/picture", data=jpeg, headers=HEADERS)
    assert reply.status_code == status, reply.get_json()
    return reply.get_json()


def face_check(payment_id, *answers):
    """Run one whole face check that gives these answers. Returns the payment after it."""
    FakeFaceCheck.answers = list(answers)
    session = post("verify-face/start", id=payment_id)["session"]
    for _ in answers:
        reply = send_picture(f"verify-face/{session}")
    return reply["payment"]


def test_face_pass_approves_a_medium_risk_payment(bank, risk, enrolled):
    risk["score"] = VERIFY
    reply = pay()
    assert reply["step"] == "face" and reply["tries_left"] == FACE_TRIES
    assert not any("code is" in message["text"] for message in reply["inbox"])   # no code is sent yet
    assert face_check(reply["id"], None) is None                                 # still going on
    bank.drop_face_check()
    done = face_check(reply["id"], None, None, "ok")
    assert done["status"] == "approved" and done["balance"] == START_BALANCE - 1000
    assert bank.log.all()[0]["face_result"] == "ok"


def test_face_fails_then_the_code_is_needed(bank, risk, enrolled):
    risk["score"] = VERIFY
    payment_id = pay()["id"]
    reply = face_check(payment_id, "not_live")
    assert reply["step"] == "face" and reply["message"] == "Try better light. Tries left: 2."
    for _ in range(FACE_TRIES - 1):
        reply = face_check(payment_id, "no_match")
    assert reply["step"] == "code" and sms_code(reply) == bank.check.code
    assert bank.log.all()[0]["face_result"] == "not_live, no_match, no_match"
    for _ in range(CODE_TRIES):
        reply = post("verify", id=payment_id, answer="wrong")
    assert reply["status"] == "held"


def test_face_can_be_skipped_for_the_code(bank, risk, enrolled):
    risk["score"] = VERIFY
    payment_id = pay()["id"]
    reply = post("verify-face/skip", id=payment_id)
    assert reply["step"] == "code"
    assert post("verify", id=payment_id, answer=sms_code(reply))["status"] == "approved"
    assert bank.log.all()[0]["face_result"] == "skipped"


def test_blocked_payment_needs_face_and_code(bank, risk, enrolled):
    risk["score"] = BLOCK
    payment_id = pay()["id"]
    post("verify-face/start", 400, id=payment_id)               # must press "It was me" first
    post("verify-face/skip", 400, id=payment_id)
    assert post("it-was-me", id=payment_id)["step"] == "face"
    post("verify-face/skip", 400, id=payment_id)                # no way around the face here
    reply = face_check(payment_id, "ok")
    assert reply["status"] == "waiting" and reply["step"] == "code"
    assert post("verify", id=payment_id, answer=sms_code(reply))["status"] == "approved"


def test_blocked_payment_is_held_when_the_face_fails(bank, risk, enrolled):
    risk["score"] = BLOCK
    payment_id = pay()["id"]
    post("it-was-me", id=payment_id)
    for _ in range(FACE_TRIES):
        reply = face_check(payment_id, "no_match")
    assert reply["status"] == "held" and reply["balance"] == START_BALANCE


def test_it_wasnt_me_stops_a_running_face_check(bank, risk, enrolled):
    risk["score"] = BLOCK
    payment_id = pay()["id"]
    post("it-was-me", id=payment_id)
    session = post("verify-face/start", id=payment_id)["session"]
    assert post("it-wasnt-me", id=payment_id)["status"] == "frozen"
    send_picture(f"verify-face/{session}", 400)


def test_restarting_after_seeing_the_action_costs_a_try(bank, risk, enrolled):
    risk["score"] = VERIFY
    payment_id = pay()["id"]
    post("verify-face/start", id=payment_id)
    reply = post("verify-face/start", id=payment_id)            # the action was not shown yet: free
    for left in range(FACE_TRIES - 1, 0, -1):
        FakeFaceCheck.answers = [None]
        send_picture(f"verify-face/{reply['session']}")         # now the user knows the action
        reply = post("verify-face/start", id=payment_id)
        assert reply["payment"]["tries_left"] == left
    FakeFaceCheck.answers = [None]
    send_picture(f"verify-face/{reply['session']}")
    reply = post("verify-face/start", id=payment_id)
    assert reply["session"] is None and reply["payment"]["step"] == "code"


def test_cancel_after_seeing_the_action_starts_the_hold(bank, risk, enrolled):
    risk["score"] = VERIFY
    payment_id = pay()["id"]
    face_check(payment_id, None)
    assert post("cancel", id=payment_id)["status"] == "held"


def test_pictures_of_an_older_check_are_refused(bank, risk, enrolled):
    risk["score"] = VERIFY
    payment_id = pay()["id"]
    old = post("verify-face/start", id=payment_id)["session"]
    post("verify-face/start", id=payment_id)
    assert "over" in send_picture(f"verify-face/{old}", 400)["message"]


# --- setting up and deleting the face ---

def dashboard():
    return server.app.test_client().get("/api/dashboard").get_json()


def test_set_up_counts_only_good_pictures(bank):
    assert dashboard()["face_enrolled"] is False
    session = post("enroll-face/start", pin=PIN)["session"]
    good, bank.embed = bank.embed, lambda picture: (_ for _ in ()).throw(FaceError("no_face", "No face found."))
    assert send_picture(f"enroll-face/{session}") == {"count": 0, "done": False, "message": "No face found."}
    bank.embed = good
    for number in range(1, ENROLL_PICTURES + 1):
        assert send_picture(f"enroll-face/{session}")["count"] == number
    assert dashboard()["face_enrolled"] is True
    send_picture(f"enroll-face/{session}", 400)                 # finished
    post("delete-face", pin=PIN)
    assert dashboard()["face_enrolled"] is False


def test_changing_the_face_needs_the_pin_and_guessing_leads_to_a_hold(bank, enrolled):
    for _ in range(PIN_TRIES - 1):
        post("delete-face", 400, pin="0000")
    assert "on hold" in post("enroll-face/start", 400, pin="0001")["message"]
    post("delete-face", 400, pin=PIN)                           # not even the right PIN now
    assert dashboard()["face_enrolled"] is True
    pay(status=400)


def test_face_cannot_be_changed_while_a_payment_waits(bank, risk, enrolled):
    risk["score"] = VERIFY
    pay()
    post("enroll-face/start", 400, pin=PIN)
    post("delete-face", 400, pin=PIN)


def test_set_up_ends_after_some_minutes(bank):
    session = post("enroll-face/start", pin=PIN)["session"]
    bank.enrolling["ends"] -= timedelta(minutes=ENROLL_MINUTES)
    send_picture(f"enroll-face/{session}", 400)


def test_unreadable_face_file_falls_back_to_codes(bank, risk, enrolled):
    store.KEY_FILE.unlink()                                     # the key is lost
    risk["score"] = VERIFY
    assert pay()["step"] == "code"


def test_bad_picture_is_refused(bank):
    session = post("enroll-face/start", pin=PIN)["session"]
    reply = server.app.test_client().post(f"/api/enroll-face/{session}/picture", data=b"hello", headers=HEADERS)
    assert reply.status_code == 400
