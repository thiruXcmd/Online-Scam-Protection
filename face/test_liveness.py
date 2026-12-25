"""
Tests for E3-S2. No camera and no pictures of real people are needed: the check is fed
made-up readings, one per frame. The face points come from a tiny 3D head model.

    venv\\Scripts\\python -m pytest face
"""

import time
from types import SimpleNamespace

import cv2
import numpy as np
import pytest

from face import liveness
from face.embedder import FaceError
from face.liveness import (CALIBRATION_FRAMES, MAX_LOST_FRAMES, MIN_POPOUT, CameraError, Face,
                           LivenessCheck, eye_aspect_ratio, judge_pictures, load_landmarker,
                           nose_popout, read_face, run_live_session)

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


BLINKS = [CLOSED, OPEN, CLOSED, OPEN]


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


def test_live_person_passes_each_action():
    assert run(["blink"], BLINKS).result is True
    assert run(["left"], [OPEN, *LEFT]).result is True
    assert run(["right"], [OPEN, *RIGHT]).result is True


def test_one_blink_is_not_enough():
    assert run(["blink"], [CLOSED, CLOSED, OPEN, OPEN]).result is None


def test_the_action_is_one_random_choice():
    chosen = [LivenessCheck().steps for _ in range(200)]
    assert all(len(steps) == 1 for steps in chosen)
    assert {steps[0] for steps in chosen} == {"blink", "left", "right"}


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
    assert run(["blink"], [squashed, OPEN] * 3).result is None


def test_a_photo_cannot_pass_the_turn():
    turned = view(PHOTO, 30, nose=0.75)   # even if the nose position looks turned
    assert run(["left"], [view(PHOTO)] + [turned] * 20).result is None


def test_losing_the_face_restarts_the_check():
    check = run(["blink", "left"], BLINKS + [None] * (MAX_LOST_FRAMES + 1))
    assert check.done == 0
    assert check.prompt == "Look straight at the camera"


def test_prompts_tell_the_user_what_to_do():
    assert run(["blink", "left"], []).prompt == "Blink twice"
    assert run(["right"], [OPEN]).prompt == "Turn your head to your RIGHT"


def test_real_model_finds_no_face_in_a_blank_picture():
    """Uses MediaPipe itself, and downloads its model the first time."""
    blank = np.full((480, 640, 3), 128, dtype=np.uint8)
    with load_landmarker() as landmarker:
        assert read_face(landmarker, blank, 0) is None


# --- The three pictures: before, during and after the action ---

def picture(embedding, score=0.99, status="ok"):
    """What InsightFace would say about a picture. `find` below just hands it over."""
    live = SimpleNamespace(status=status, live_score=score, is_live=score and score >= 0.95)
    return SimpleNamespace(embedding=np.array(embedding, dtype=float), liveness=live)


def judge(before, during, after):
    return judge_pictures(before, during, after, find=lambda face: face)


ME, SOMEONE_ELSE = [1.0, 0.0], [0.0, 1.0]


def test_live_pictures_of_one_person_pass():
    result = judge(picture(ME, 0.99), picture([0.6, 0.8], 0.10), picture(ME, 0.97))
    assert result.reason == "ok"
    assert result.live_score == 0.97   # the lower of the two front pictures
    assert np.allclose(result.embedding, ME)


def test_a_fake_or_unreadable_picture_is_not_live():
    assert judge(picture(ME, 0.99), picture(ME), picture(ME, 0.50)).reason == "not_live"
    unreadable = judge(picture(ME, None, "input_rejected"), picture(ME), picture(ME))
    assert (unreadable.reason, unreadable.live_score) == ("not_live", None)
    assert "Move back" in unreadable.message   # better light would not help here


def test_swapping_the_face_fails():
    assert judge(picture(ME), picture(SOMEONE_ELSE), picture(ME)).reason == "challenge_failed"
    assert judge(picture(ME), picture(ME), picture(SOMEONE_ELSE)).reason == "challenge_failed"


def test_picture_with_two_faces_gives_its_reason():
    def find(face):
        raise FaceError("multiple_faces", "message")

    assert judge_pictures(1, 2, 3, find=find).reason == "multiple_faces"


# --- The webcam loop, with a fake camera and made-up readings ---

@pytest.fixture
def play(monkeypatch):
    """Returns a function that runs a session where picture number n gives reading number n.

    A reading is a Face, or the number of faces when that is not one.
    """
    def start(steps, readings, key=0, seconds_per_frame=0.03, camera_works=True):
        state = SimpleNamespace(frame=-1, released=False, judged=None)

        class FakeCamera:
            def read(self):
                state.frame += 1
                return camera_works, np.full((4, 4, 3), state.frame % 256, np.uint8)

            def release(self):
                state.released = True

        def fake_read_faces(landmarker, frame, timestamp_ms):
            reading = readings[min(state.frame, len(readings) - 1)]   # the last one repeats
            return (reading, None) if isinstance(reading, int) else (1, reading)

        def fake_judge(*pictures):
            state.judged = [int(p[0, 0, 0]) for p in pictures]
            return liveness.Session("ok", "passed")

        monkeypatch.setattr(liveness, "load_model", lambda: None)
        monkeypatch.setattr(liveness, "load_landmarker", lambda: SimpleNamespace(close=lambda: None))
        monkeypatch.setattr(liveness, "read_faces", fake_read_faces)
        monkeypatch.setattr(liveness, "judge_pictures", fake_judge)
        monkeypatch.setattr(cv2, "VideoCapture", lambda number: FakeCamera())
        monkeypatch.setattr(cv2, "imshow", lambda title, picture: None)
        monkeypatch.setattr(cv2, "waitKey", lambda delay: key)
        monkeypatch.setattr(cv2, "destroyAllWindows", lambda: None)
        monkeypatch.setattr(time, "monotonic", lambda: 100 + max(state.frame, 0) * seconds_per_frame)
        state.steps = steps
        try:
            session = run_live_session(steps)
            state.reason, state.message = session.reason, session.message
        finally:
            assert state.released   # the camera is always turned off
        return state
    return start


LOOK = [OPEN] * CALIBRATION_FRAMES


def test_session_keeps_pictures_before_during_and_after(play):
    session = play(["left"], LOOK + [OPEN, *LEFT, OPEN])
    first = CALIBRATION_FRAMES - 1
    assert session.reason == "ok"
    assert session.judged == [first, first + 2, first + 5]   # last look, first turned, back again


def test_blink_session_passes(play):
    assert play(["blink"], LOOK + BLINKS + [OPEN]).reason == "ok"


@pytest.mark.parametrize("readings, reason", [
    ([0], "no_face"),                                       # nobody there
    ([2], "multiple_faces"),                                # two people
    ([OPEN], "challenge_failed"),                           # a still photo: time runs out
    (LOOK + [OPEN, *RIGHT], "challenge_failed"),            # turned the wrong way
    (LOOK + [OPEN, 0], "no_face"),                          # the face leaves during the action
    (LOOK + [OPEN, *LEFT, 0], "no_face"),                   # ... or after it
    (LOOK + [OPEN, *LEFT], "challenge_failed"),             # never looks back
])
def test_session_that_goes_wrong(play, readings, reason):
    session = play(["left"], readings)
    assert session.reason == reason
    assert session.judged is None


def test_action_must_be_done_in_time(play):
    waiting = [OPEN] * 100   # at 0.1 seconds each this is longer than TIME_LIMIT
    assert play(["left"], LOOK + waiting + LEFT, seconds_per_frame=0.1).reason == "challenge_failed"


def test_running_out_of_time_says_how_close_it_was(play):
    one_blink = play(["blink"], LOOK + [CLOSED, OPEN])
    assert "1 of 2 blinks seen" in one_blink.message
    never_back = play(["left"], LOOK + [OPEN, *LEFT])
    assert "Look straight at the camera" in never_back.message
    assert "nose position 0.75 (needs 0.68)" in never_back.message


def test_cancel_and_missing_camera(play):
    assert play(["left"], [OPEN], key=ord("q")).reason == "challenge_failed"
    with pytest.raises(CameraError):
        play(["left"], [OPEN], camera_works=False)


def test_a_clock_that_has_not_moved_is_fine(monkeypatch):
    """Windows' clock ticks about every 15 ms, so two pictures can get the same time.

    MediaPipe itself is used here, because it is the one that would complain.
    """
    keys = iter([0, 0, ord("q")])   # three pictures, then cancel
    camera = SimpleNamespace(read=lambda: (True, np.full((480, 640, 3), 128, np.uint8)))
    monkeypatch.setattr(cv2, "imshow", lambda title, picture: None)
    monkeypatch.setattr(cv2, "waitKey", lambda delay: next(keys))
    monkeypatch.setattr(time, "monotonic", lambda: 100.0)   # the clock stands still
    with load_landmarker() as landmarker:
        assert liveness.record_session(camera, landmarker, LivenessCheck()).message == "Cancelled."
