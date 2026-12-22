"""Tests for the backend. Run: venv\\Scripts\\python -m pytest app"""

from app.server import app

HEADERS = {"X-Demo": "1"}


def test_request_without_header_is_refused():
    assert app.test_client().post("/api/check-url").status_code == 403


def test_link_check_answers():
    reply = app.test_client().post("/api/check-url", json={"url": "http://192.0.2.44/sbi/login.php"},
                                   headers=HEADERS).get_json()
    assert reply["action"] in ("open", "warn", "block")


def test_score_is_between_0_and_1():
    body = {"amount": 500, "receiver": "friend-1", "history": 30}
    reply = app.test_client().post("/api/score-transaction", json=body, headers=HEADERS).get_json()
    assert 0 <= reply["score"] <= 1
