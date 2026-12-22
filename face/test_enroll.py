"""
Tests for E3-S1. No camera and no pictures of real people are needed.

    venv\\Scripts\\python -m pytest face
"""

import numpy as np
import pytest

from face import store
from face.enroll import FaceError, enroll, get_embedding

FRAMES = ["picture 1", "picture 2", "picture 3"]   # stand-ins for camera pictures


@pytest.fixture(autouse=True)
def temp_storage(tmp_path, monkeypatch):
    """Keep test files and the test key away from the real ones."""
    monkeypatch.setattr(store, "FACES_DIR", tmp_path / "faces")
    monkeypatch.setattr(store, "KEY_FILE", tmp_path / "test.key")


def fake_embed(frame):
    return np.array([0.6, 0.8], dtype=np.float32)


def test_enroll_saves_only_an_encrypted_embedding(tmp_path):
    assert enroll("asha", FRAMES, embed=fake_embed)["ok"]

    assert [f.name for f in (tmp_path / "faces").iterdir()] == ["asha.bin"]
    on_disk = (tmp_path / "faces" / "asha.bin").read_bytes()
    assert fake_embed(None).tobytes() not in on_disk   # not stored as plain numbers
    assert np.allclose(store.load_embedding("asha"), [0.6, 0.8])


def test_nothing_is_saved_when_a_picture_has_no_face():
    def embed(frame):
        if frame == "picture 2":
            raise FaceError("No face found.")
        return fake_embed(frame)

    result = enroll("asha", FRAMES, embed=embed)
    assert result == {"ok": False, "message": "Picture 2: No face found."}
    assert store.load_embedding("asha") is None


def test_too_few_pictures():
    assert not enroll("asha", FRAMES[:1], embed=fake_embed)["ok"]


def test_user_id_cannot_leave_the_folder():
    with pytest.raises(ValueError):
        store.save_embedding("../asha", [1.0])


def test_real_model_finds_no_face_in_a_blank_picture():
    """Uses the real detector, so it is slow and downloads the models the first time."""
    blank = np.full((480, 640, 3), 128, dtype=np.uint8)
    with pytest.raises(FaceError, match="No face found"):
        get_embedding(blank)
