"""
Tests for the face check of the web app. No camera and no pictures of real people are needed:
picture number n simply gives reading number n.

    venv\\Scripts\\python -m pytest face/test_web_check.py
"""

import time
from types import SimpleNamespace

import cv2
import numpy as np
import pytest

from face import liveness, store, web_check
from face.liveness import Session
from face.test_liveness import CLOSED, LOOK, OPEN
from face.web_check import WebFaceCheck, to_picture

BLINK_TWICE = LOOK + [CLOSED, OPEN, CLOSED, OPEN, OPEN]


@pytest.fixture
def check(monkeypatch, tmp_path):
    """A check for the enrolled user "asha" that asks for a blink. The test feeds it readings."""
    monkeypatch.setattr(store, "FACES_DIR", tmp_path / "faces")
    monkeypatch.setattr(store, "KEY_FILE", tmp_path / "test.key")
    store.save_embedding("asha", [1.0, 0.0])
    monkeypatch.setattr(web_check, "load_landmarker", lambda: SimpleNamespace(close=lambda: None))
    monkeypatch.setattr(web_check, "LivenessCheck", lambda: liveness.LivenessCheck(["blink"]))
    # The "picture" is the reading itself, so this only has to hand it back.
    monkeypatch.setattr(liveness, "read_faces", lambda landmarker, reading, ms: (int(reading is not None), reading))
    return WebFaceCheck("asha")


def feed(check, readings):
    """Send pictures until there is an answer."""
    for reading in readings:
        answer = check.add(reading)
        if answer:
            return answer


def live(monkeypatch, embedding):
    monkeypatch.setattr(web_check, "judge_pictures", lambda *pictures: Session("ok", "", 0.99, np.array(embedding)))


def test_live_and_matching_passes(check, monkeypatch):
    live(monkeypatch, [1.0, 0.0])
    result, _ = feed(check, BLINK_TWICE)
    assert result["passed"] and result["reason"] == "ok"


def test_live_but_someone_else_fails(check, monkeypatch):
    live(monkeypatch, [0.0, 1.0])
    result, message = feed(check, BLINK_TWICE)
    assert result["reason"] == "no_match" and "does not match" in message


def test_failed_liveness_gives_its_message(check, monkeypatch):
    monkeypatch.setattr(web_check, "judge_pictures", lambda *pictures: Session("not_live", "Hold still.", 0.1))
    result, message = feed(check, BLINK_TWICE)
    assert (result["passed"], result["reason"], message) == (False, "not_live", "Hold still.")


def test_a_still_photo_runs_out_of_time(check, monkeypatch):
    clock = iter(range(1000))   # one second per picture
    monkeypatch.setattr(time, "monotonic", lambda: next(clock))
    result, message = feed(check, [OPEN] * 100)
    assert result["reason"] == "challenge_failed" and "Time ran out" in message


def test_the_action_is_only_shown_after_a_face_was_seen(check):
    feed(check, LOOK[:-1])
    assert not check.action_shown and check.prompt == "Look straight at the camera"
    feed(check, LOOK[-1:])
    assert check.action_shown and check.prompt == "Blink twice"


def test_only_real_pictures_are_accepted():
    jpeg = cv2.imencode(".jpg", np.zeros((8, 6, 3), np.uint8))[1].tobytes()
    assert to_picture(jpeg).shape == (8, 6, 3)
    for data in (b"", b"hello"):
        with pytest.raises(ValueError):
            to_picture(data)
