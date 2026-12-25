"""
Tests for the matching. They use short made-up embeddings, so no webcam or model is needed.

    venv\\Scripts\\python -m pytest face/test_verify.py
"""

import numpy as np
import pytest

from face import store, verify
from face.embedder import FaceError
from face.liveness import Session
from face.verify import cosine_similarity, match_embedding, match_picture


@pytest.fixture(autouse=True)
def enrolled_user(tmp_path, monkeypatch):
    """Enroll "asha" in a temporary folder and fix the threshold, so tuning cannot break tests."""
    monkeypatch.setattr(store, "FACES_DIR", tmp_path / "faces")
    monkeypatch.setattr(store, "KEY_FILE", tmp_path / "test.key")
    monkeypatch.setattr(verify, "MATCH_THRESHOLD", 0.5)
    store.save_embedding("asha", [1.0, 0.0])


def test_cosine_similarity():
    assert cosine_similarity([1, 0], [1, 0]) == pytest.approx(1)
    assert cosine_similarity([1, 0], [0, 1]) == pytest.approx(0)
    assert cosine_similarity([1, 0], [-1, 0]) == pytest.approx(-1)
    assert cosine_similarity([2, 0], [5, 0]) == pytest.approx(1)   # length does not matter


def test_same_person_passes():
    result = match_embedding("asha", np.array([0.8, 0.6]))
    assert result == {"passed": True, "similarity": pytest.approx(0.8), "live_score": None, "reason": "ok"}


def test_other_person_fails_and_the_similarity_is_reported():
    result = match_embedding("asha", np.array([0.3, 0.954]))
    assert not result["passed"]
    assert result["reason"] == "no_match"
    assert result["similarity"] == pytest.approx(0.3, abs=0.01)


def test_exactly_on_the_threshold_passes(monkeypatch):
    monkeypatch.setattr(verify, "MATCH_THRESHOLD", 1.0)
    assert match_embedding("asha", np.array([1.0, 0.0]))["passed"]


def test_unknown_user_is_not_enrolled():
    result = match_embedding("ravi", np.array([1.0, 0.0]))
    assert result == {"passed": False, "similarity": None, "live_score": None, "reason": "not_enrolled"}


@pytest.mark.parametrize("reason", ["no_face", "multiple_faces"])
def test_unusable_picture_gives_its_reason(reason):
    def embed(picture):
        raise FaceError(reason, "message")

    result = match_picture("asha", "picture", embed)
    assert (result["passed"], result["reason"]) == (False, reason)


def test_broken_numbers_never_pass():
    assert not match_embedding("asha", np.array([np.nan, 0.0]))["passed"]


# --- The full check: liveness first, then the match ---

def test_live_and_matching_passes():
    session = Session("ok", "", 0.98, np.array([1.0, 0.0]))
    assert verify.verify("asha", lambda: session) == {
        "passed": True, "similarity": pytest.approx(1.0), "live_score": 0.98, "reason": "ok"}


def test_live_but_someone_else_fails():
    result = verify.verify("asha", lambda: Session("ok", "", 0.98, np.array([0.0, 1.0])))
    assert (result["passed"], result["reason"], result["live_score"]) == (False, "no_match", 0.98)


@pytest.mark.parametrize("reason", ["no_face", "multiple_faces", "not_live", "challenge_failed"])
def test_failed_liveness_is_never_matched(reason):
    result = verify.verify("asha", lambda: Session(reason, "", 0.10))
    assert result == {"passed": False, "similarity": None, "live_score": 0.10, "reason": reason}


def test_camera_stays_off_for_an_unknown_user():
    result = verify.verify("ravi", lambda: pytest.fail("camera was used"))
    assert result["reason"] == "not_enrolled"
