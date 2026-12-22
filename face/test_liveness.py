"""
Tests for E3-S2. No camera and no pictures of real people are needed: the check is fed
made-up readings, one per frame. The face points come from a tiny 3D head model.

    venv\\Scripts\\python -m pytest face
"""

import time

import numpy as np

from face.liveness import (CALIBRATION_FRAMES, MAX_LOST_FRAMES, MIN_POPOUT, Face, LivenessCheck,
                           eye_aspect_ratio, load_landmarker, nose_popout, read_face,
                           run_webcam_check)

# (x, y, depth) of the 4 eye corners, the 2 mouth corners and, last, the nose tip.
HEAD = np.array([(-45, -30, 0), (-15, -30, 0), (15, -30, 0), (45, -30, 0),
                 (-25, 35, 0), (25, 35, 0), (0, 5, 30)], dtype=float)
PHOTO = HEAD * [1, 1, 0]    # the same face with no depth


def view(model, degrees=0, ear=0.30, nose=0.50, tall=0.72):
    """What the camera sees when the model is turned by some degrees."""
    angle = np.radians(degrees)
    x = model[:, 0] * np.cos(angle) + model[:, 2] * np.sin(angle)
    points = np.column_stack([x, model[:, 1]])
    return Face(ear, nose, tall, points[:6], points[6])


OPEN = view(HEAD)                           # eyes open, looking straight
CLOSED = view(HEAD, ear=0.08)               # eyes closed, looking straight
LEFT = [view(HEAD, 30, nose=0.75)] * 3      # head turned to the user's left
RIGHT = [view(HEAD, -30, nose=0.25)] * 3    # head turned to the user's right


def run(steps, frames):
    """Calibrate, then feed the frames to a new check."""
    check = LivenessCheck(steps)
    for frame in [OPEN] * CALIBRATION_FRAMES + frames:
        check.update(frame)
    return check


def test_eye_aspect_ratio_drops_when_the_eye_closes():
    open_eye = [(0, 0), (1, -1), (2, -1), (3, 0), (2, 1), (1, 1)]
    closed_eye = [(0, 0), (1, -0.1), (2, -0.1), (3, 0), (2, 0.1), (1, 0.1)]
    assert eye_aspect_ratio(open_eye) > 3 * eye_aspect_ratio(closed_eye)


def test_live_person_passes_in_either_order():
    assert run(["blink", "left"], [CLOSED, OPEN, OPEN, *LEFT]).result is True
    assert run(["right", "blink"], [OPEN, *RIGHT, OPEN, CLOSED, OPEN]).result is True


def test_still_photo_never_passes():
    assert run(["blink", "left"], [OPEN] * 200).result is None   # the time limit ends it


def test_turning_the_wrong_way_fails():
    check = run(["left", "blink"], [OPEN, *RIGHT])
    assert check.result is False
    assert "wrong way" in check.prompt


def test_head_already_turned_does_not_count():
    assert run(["left"], LEFT).result is None


def test_only_a_real_head_makes_the_nose_pop_out():
    assert nose_popout(OPEN, view(HEAD, 30)) > 2 * MIN_POPOUT
    assert nose_popout(view(PHOTO), view(PHOTO, 30)) < MIN_POPOUT / 2


def test_tilting_a_photo_is_not_a_blink():
    squashed = view(PHOTO, ear=0.15, tall=0.45)   # photo tipped back: eyes and face shorter
    assert run(["blink"], [squashed, OPEN]).result is None


def test_a_photo_cannot_pass_the_turn():
    turned = view(PHOTO, 30, nose=0.75)   # even if the nose position looks turned
    assert run(["left"], [view(PHOTO)] + [turned] * 20).result is None


def test_losing_the_face_restarts_the_check():
    check = run(["blink", "left"], [CLOSED, OPEN] + [None] * (MAX_LOST_FRAMES + 1))
    assert check.done == 0
    assert check.prompt == "Look straight at the camera"


def test_prompts_tell_the_user_what_to_do():
    assert run(["blink", "left"], []).prompt == "Please blink"
    assert run(["right"], [OPEN]).prompt == "Turn your head to your RIGHT"


def test_real_model_finds_no_face_in_a_blank_picture():
    """Uses MediaPipe itself, and downloads its model the first time."""
    blank = np.full((480, 640, 3), 128, dtype=np.uint8)
    with load_landmarker() as landmarker:
        assert read_face(landmarker, blank, 0) is None


def test_webcam_loop_copes_with_a_clock_that_has_not_moved(monkeypatch):
    """Windows' clock ticks about every 15 ms, so two pictures can get the same time."""
    import cv2

    class FakeCamera:
        def isOpened(self):
            return True

        def read(self):
            return True, np.full((480, 640, 3), 128, dtype=np.uint8)

        def release(self):
            pass

    keys = iter([0, 0, ord("q")])   # show three pictures, then cancel
    monkeypatch.setattr(cv2, "VideoCapture", lambda number: FakeCamera())
    monkeypatch.setattr(cv2, "imshow", lambda title, picture: None)
    monkeypatch.setattr(cv2, "waitKey", lambda delay: next(keys))
    monkeypatch.setattr(cv2, "destroyAllWindows", lambda: None)
    monkeypatch.setattr(time, "monotonic", lambda: 100.0)   # the clock stands still

    assert run_webcam_check() == (False, "Cancelled.")
