"""Tests for the saved decision log. Run: venv\\Scripts\\python -m pytest app

`bank`, `risk`, `pay` and `post` are shared with test_bank.py. Every test gets its own empty log file.
"""

from datetime import date, datetime

from app import server
from app.bank import PIN, DemoBank
from app.decision_log import LOCATION_FLAGS, DecisionLog
from app.test_bank import BLOCK, VERIFY, bank, pay, post, risk, sms_code   # noqa: F401


def test_every_part_of_a_decision_is_saved(bank):
    bank.trip = (date.today(), date.today())
    pay(receiver="stranger", device="new-phone", city="Dubai", openedLink="http://bad.example")
    row = bank.log.all()[0]
    assert row["link"] == "warn" and row["risk"] == 0.25 and row["action"] == "approve"
    assert row["status"] == "approved" and row["outcome"] == "Approved" and row["finished"]
    assert row["face_result"] is None                          # approved without a face check
    for flag in ["new_receiver", "new_device", "travel_mode", "location_shared", *LOCATION_FLAGS]:
        assert row[flag] == 1, flag


def test_usual_payment_has_no_flags(bank):
    pay(receiver="amma@demobank")
    row = bank.log.all()[0]
    assert row["location_shared"] == 1
    for flag in ["new_receiver", "new_device", "travel_mode", *LOCATION_FLAGS]:
        assert row[flag] == 0, flag


def test_without_consent_the_location_flags_are_empty(bank):
    pay(city=None)
    row = bank.log.all()[0]
    assert row["location_shared"] == 0 and all(row[flag] is None for flag in LOCATION_FLAGS)


def test_no_city_or_code_in_the_file(bank, risk):
    risk["score"] = VERIFY
    code = sms_code(pay(city="Dubai"))
    content = bank.log.path.read_bytes()
    assert b"shop" in content                                  # the row really is in this file
    assert b"Dubai" not in content and code.encode() not in content


def test_the_outcome_is_updated(bank, risk):
    risk["score"] = VERIFY
    reply = pay()
    row = bank.log.all()[0]
    assert row["status"] == "waiting" and row["finished"] is None
    post("verify", id=reply["id"], answer=sms_code(reply))
    risk["score"] = BLOCK
    post("it-wasnt-me", id=pay()["id"])
    assert [r["status"] for r in bank.log.all()] == ["approved", "frozen"]


def test_log_survives_a_restart(bank, risk):
    pay()
    risk["score"] = VERIFY
    pay()                                                      # still waiting when the server stops
    after = DemoBank(datetime.now(), DecisionLog(bank.log.path), score=bank.score, scan=bank.scan)
    first, second = after.log.all()
    assert first["outcome"] == "Approved"
    assert second["status"] == "cancelled" and "restarted" in second["outcome"]
    new = after.pay({"amount": 10, "receiver": "shop"}, datetime.now())
    assert new["id"] == 3                                      # ids go on, they are never reused


def test_no_payment_if_the_log_cannot_be_written(bank, monkeypatch):
    def broken(row):
        raise OSError("disk full")
    monkeypatch.setattr(bank.log, "add", broken)
    balance = bank.balance
    try:
        bank.pay({"amount": 10, "receiver": "shop"}, datetime.now())
    except OSError:
        pass
    assert bank.balance == balance and bank.open is None


def test_receiver_text_cannot_change_the_database(bank):
    name = "x'); DROP TABLE decisions; --"
    pay(receiver=name)
    assert bank.log.all()[0]["receiver"] == name


def test_dashboard_counts_come_from_the_saved_log(bank, risk):
    pay()
    risk["score"] = VERIFY
    post("cancel", id=pay()["id"])
    risk["score"] = BLOCK
    post("cancel", id=pay()["id"])                             # blocked and cancelled: no false positive
    reply = post("it-was-me", id=pay()["id"])
    post("verify", id=reply["id"], answer=sms_code(reply))
    post("verify", id=reply["id"], answer=PIN)
    counts = server.app.test_client().get("/api/dashboard").get_json()["counts"]
    assert counts == {"payments": 4, "approve": 1, "verify": 1, "block": 2, "waiting": 0, "false_positives": 1}
