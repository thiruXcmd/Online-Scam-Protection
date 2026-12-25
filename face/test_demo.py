"""
Tests for the demo menu, with typed answers made up. No webcam or model is needed.

    venv\\Scripts\\python -m pytest face/test_demo.py
"""

import pytest

from face import demo
from face.liveness import CameraError, Session


@pytest.fixture
def type_in(monkeypatch, capsys):
    """Returns a function that runs the menu with these answers and gives back what it printed."""
    def run(*answers):
        answers = iter(answers)
        monkeypatch.setattr("builtins.input", lambda question: next(answers))
        demo.main()
        return capsys.readouterr().out
    return run


def test_verify_shows_the_result(type_in, monkeypatch):
    result = {"passed": False, "similarity": 0.1234, "live_score": None, "reason": "no_match"}
    monkeypatch.setattr(demo, "verify", lambda user_id, session: result)
    printed = type_in("2", "asha", "4")
    assert "NOT PASSED" in printed and "0.123" in printed and "not measured" in printed


def test_the_exact_cause_is_shown(type_in, monkeypatch):
    live = Session("challenge_failed", "You turned the wrong way.")
    monkeypatch.setattr(demo, "run_live_session", lambda: live)
    monkeypatch.setattr("face.verify.load_embedding", lambda user_id: [1.0])
    assert "Liveness check: You turned the wrong way." in type_in("2", "asha", "4")


def test_a_score_just_under_the_limit_does_not_look_like_a_pass():
    assert demo.score_text(0.9497, 0.95) == "0.949 (needs 0.95)"


def test_every_reason_has_a_text(capsys):
    for reason in ["ok", "no_face", "multiple_faces", "not_live", "challenge_failed", "no_match", "not_enrolled"]:
        demo.show_result({"passed": reason == "ok", "similarity": None, "live_score": None, "reason": reason})
    assert capsys.readouterr().out.count("NOT PASSED") == 6


def test_delete_asks_first(type_in, monkeypatch):
    deleted = []
    monkeypatch.setattr(demo, "delete_user", lambda user_id: deleted.append(user_id) or True)
    assert "Nothing was deleted" in type_in("3", "asha", "n", "4")
    assert deleted == []
    assert "Deleted." in type_in("3", "asha", "y", "4")
    assert deleted == ["asha"]


def test_problems_do_not_stop_the_menu(type_in, monkeypatch):
    def no_camera(user_id, session):
        raise CameraError("No camera.")

    monkeypatch.setattr(demo, "verify", no_camera)
    printed = type_in("9", "2", "asha", "3", "../asha", "y", "4")
    assert "Please type 1, 2, 3 or 4." in printed
    assert "No camera." in printed
    assert "user id may only contain" in printed
