"""
Tests for enrollment. No camera and no pictures of real people are needed.

    venv\\Scripts\\python -m pytest face/test_enroll.py
"""

from types import SimpleNamespace

import cv2
import numpy as np
import pytest

from face import enroll as enroll_module
from face import store
from face.config import ENROLL_PICTURES
from face.embedder import FaceError
from face.enroll import (CameraError, capture_from_webcam, check_quality, delete_user, enroll,
                         enroll_from_webcam)

FRAMES = ["a", "b", "c", "d", "e"]   # stand-ins for camera pictures


@pytest.fixture(autouse=True)
def temp_storage(tmp_path, monkeypatch):
    """Keep test files and the test key away from the real ones."""
    monkeypatch.setattr(store, "FACES_DIR", tmp_path / "faces")
    monkeypatch.setattr(store, "KEY_FILE", tmp_path / "test.key")


def fake_embed(frame):
    return np.array([0.6, 0.8], dtype=np.float32)


def test_only_an_encrypted_embedding_is_saved(tmp_path):
    assert enroll("asha", FRAMES, embed=fake_embed)["ok"]

    assert [f.name for f in (tmp_path / "faces").iterdir()] == ["asha.bin"]
    on_disk = (tmp_path / "faces" / "asha.bin").read_bytes()
    assert b"embedding" not in on_disk and b"asha" not in on_disk   # nothing readable
    assert np.allclose(store.load_embedding("asha"), [0.6, 0.8])


def test_average_is_scaled_to_length_one():
    answers = iter([[1, 0], [0.8, 0.6], [1, 0], [0.8, 0.6], [1, 0]])
    assert enroll("asha", FRAMES, embed=lambda frame: np.array(next(answers), float))["ok"]
    saved = store.load_embedding("asha")
    assert np.linalg.norm(saved) == pytest.approx(1)
    assert np.allclose(saved, np.array([4.6, 1.2]) / np.linalg.norm([4.6, 1.2]))


def test_nothing_is_saved_when_a_picture_has_no_face():
    def embed(frame):
        if frame == "b":
            raise FaceError("no_face", "No face found.")
        return fake_embed(frame)

    assert enroll("asha", FRAMES, embed=embed) == {"ok": False, "message": "Picture 2: No face found."}
    assert store.load_embedding("asha") is None


def test_a_second_person_cannot_be_mixed_in():
    def embed(frame):
        return np.array([0.0, 1.0] if frame == "e" else [1.0, 0.0])

    assert "Picture 5" in enroll("asha", FRAMES, embed=embed)["message"]
    assert store.load_embedding("asha") is None


def test_too_few_pictures():
    assert not enroll("asha", FRAMES[:1], embed=fake_embed)["ok"]


def test_delete_user():
    enroll("asha", FRAMES, embed=fake_embed)
    assert delete_user("asha") is True
    assert store.load_embedding("asha") is None
    assert delete_user("asha") is False


def test_user_id_cannot_leave_the_folder():
    for action in (lambda: store.save_embedding("../asha", [1.0]), lambda: delete_user("../asha")):
        with pytest.raises(ValueError):
            action()


def test_a_file_from_another_user_or_model_is_not_accepted(monkeypatch):
    store.save_embedding("asha", [1.0])
    copied = (store.FACES_DIR / "asha.bin").read_bytes()
    (store.FACES_DIR / "ravi.bin").write_bytes(copied)
    assert store.load_embedding("ravi") is None

    monkeypatch.setattr(store, "MODEL_PACK", "another_model")
    assert store.load_embedding("asha") is None


def test_quality_check():
    def check(brightness, width):
        frame = np.full((480, 640, 3), brightness, dtype=np.uint8)
        check_quality(frame, SimpleNamespace(bbox=np.array([-5.0, 10, width, 200])))

    check(128, 200)   # a good picture raises nothing
    for brightness, width, message in [(20, 200, "too dark"), (250, 200, "too bright"), (128, 50, "too far")]:
        with pytest.raises(FaceError, match=message):
            check(brightness, width)


class FakeCamera:
    """Stands in for the webcam. `working=False` acts like a missing camera."""

    def __init__(self, working=True):
        self.working, self.released = working, False

    def read(self):
        return self.working, np.zeros((480, 640, 3), np.uint8) if self.working else None

    def release(self):
        self.released = True


@pytest.fixture
def fake_webcam(monkeypatch):
    """Use a fake camera and no real window. The test chooses which keys are pressed."""
    def start(keys="", working=True):
        camera, keys = FakeCamera(working), iter(keys)
        monkeypatch.setattr(cv2, "VideoCapture", lambda number: camera)
        monkeypatch.setattr(cv2, "imshow", lambda title, picture: None)
        monkeypatch.setattr(cv2, "waitKey", lambda delay: ord(next(keys)))
        monkeypatch.setattr(cv2, "destroyAllWindows", lambda: None)
        return camera
    return start


def test_webcam_bad_picture_is_not_counted(fake_webcam):
    camera = fake_webcam(keys=" " * (ENROLL_PICTURES + 1))   # one extra press for the bad one
    calls = []

    def embed(frame):
        calls.append(frame)
        if len(calls) == 2:
            raise FaceError("no_face", "No face found.")
        return fake_embed(frame)

    assert len(capture_from_webcam(embed)) == ENROLL_PICTURES
    assert len(calls) == ENROLL_PICTURES + 1
    assert camera.released


def test_webcam_cancel_and_missing_camera(fake_webcam):
    camera = fake_webcam(keys=" q")
    assert capture_from_webcam(fake_embed) == []
    assert camera.released

    camera = fake_webcam(working=False)
    with pytest.raises(CameraError):
        capture_from_webcam(fake_embed)
    assert camera.released


def test_camera_stays_off_without_consent(monkeypatch):
    monkeypatch.setattr("builtins.input", lambda question: "n")
    monkeypatch.setattr(enroll_module, "capture_from_webcam", lambda: pytest.fail("camera was used"))
    assert "camera was not used" in enroll_from_webcam("asha")
