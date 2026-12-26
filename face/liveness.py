"""
E3-S2: Liveness check, so that a photo or a replayed video is not accepted as a person.

Two checks, and both must pass:
  Passive: InsightFace's liveness model looks at the picture and gives a score from 0 to 1
           for "this is a real face, not a print or a screen". The user does nothing.
  Active:  the user must do one action, chosen at random, within 8 seconds:
           blink twice, turn left or turn right.

Moving a photo can imitate the actions (tilting it squashes the eyes), so two more things
are checked, using the fact that a photo is flat and a head is not:
  - while blinking, the face as a whole must not get shorter or taller
  - while turning, the nose tip must move differently from the eyes and mouth ("pop-out")

Three pictures are kept in memory: before, during and after the action. The face must be the
same person in all three, so nobody can do the action for a photo of someone else. The last
one is also used for matching (face/verify.py), so it comes from the same live session.
The slow InsightFace model runs on these three only, after the camera is off; running it on
every picture would make the camera too slow to see a blink. No picture is saved.

MediaPipe's Face Landmarker finds 478 points on the face. We use:
  - 6 points around each eye for the Eye Aspect Ratio (EAR): eye height / eye width.
    It drops sharply when the eye closes.
  - the nose tip and the two sides of the face, to see which way the head is turned.

Test it from the project root (Q cancels). Add an action to choose it yourself:
    venv\\Scripts\\python -m face.liveness
    venv\\Scripts\\python -m face.liveness blink        (or left, or right)
The first run downloads the models.

Limits: a recorded video has about 1 chance in 3 of showing the right action, and then only
the passive check can stop it. A live deepfake can follow the instructions and may fool both.
Poor light, glasses and cheap cameras can cause a real person to be rejected.
"""

import os
import random
import sys
import time
import urllib.request
from collections import namedtuple
from contextlib import contextmanager
from pathlib import Path

import numpy as np

from face.config import LOOK_LIMIT, RETURN_LIMIT, SAME_FACE_THRESHOLD, TIME_LIMIT
from face.embedder import FaceError, find_one_face, load_model, normalise

MODEL_FILE = Path("data/models/face_landmarker.task")
MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/face_landmarker/"
             "face_landmarker/float16/1/face_landmarker.task")

# Point numbers in the Face Mesh. Eye points are in the order: corner, top, top,
# other corner, bottom, bottom.
RIGHT_EYE = [33, 160, 158, 133, 153, 144]
LEFT_EYE = [362, 385, 387, 263, 373, 380]
NOSE_TIP, FACE_SIDE_A, FACE_SIDE_B = 1, 234, 454   # side A is on the left of the picture
# Points that lie roughly in one flat plane: the 4 eye corners and the 2 mouth corners.
FLAT_POINTS = [33, 133, 362, 263, 61, 291]

# What is measured in each camera picture.
#   ear: how open the eyes are          nose: which way the head is turned (0 to 1)
#   tall: face height / eye width       flat, tip: positions of FLAT_POINTS and the nose tip
Face = namedtuple("Face", "ear nose tall flat tip")

# Settings for the actions. They are starting values; tune them after testing with real people.
CALIBRATION_FRAMES = 10    # frames used to learn how open this person's eyes normally are
CLOSED_FRACTION = 0.60     # eyes count as closed below 60% of normal
OPEN_FRACTION = 0.85       # and as open again above 85% of normal
FRONT = (0.40, 0.60)       # nose position while looking straight (0.5 = centre)
TURNED_LEFT = 0.68         # nose position when the user has turned to their own left
TURNED_RIGHT = 0.32        # ... and to their own right
MAX_TALL_CHANGE = 0.10     # a blink only counts if the face height changes less than 10%
MIN_POPOUT = 0.07          # a turn only counts if the nose pops out at least this much
TURN_FRAMES = 3            # ... for this many pictures in a row
MAX_LOST_FRAMES = 10       # face missing for longer than this restarts the check
BLINKS_NEEDED = 2

PROMPTS = {
    "blink": "Blink twice",
    "left": "Turn your head to your LEFT",
    "right": "Turn your head to your RIGHT",
}


# How a session ended. reason: ok, no_face, multiple_faces, not_live or challenge_failed.
# embedding: from the last picture, only when the reason is "ok".
Session = namedtuple("Session", "reason message live_score embedding", defaults=(None, None))


class CameraError(Exception):
    """The camera is missing, busy or stopped."""


def eye_aspect_ratio(eye):
    """Height of the eye divided by its width. `eye` is 6 (x, y) points."""
    p1, p2, p3, p4, p5, p6 = np.asarray(eye, dtype=float)
    height = np.linalg.norm(p2 - p6) + np.linalg.norm(p3 - p5)
    width = 2 * np.linalg.norm(p1 - p4)
    return height / width


def nose_popout(front, now):
    """How far the nose tip is from where it would be if the face were a flat picture.

    We find the stretch / tilt / shift that best moves the eye and mouth corners from the
    front view to the current view, and apply it to the front view's nose tip. For a photo
    the answer matches the real nose tip (value near 0). A real nose sticks out, so when
    the head turns it ends up somewhere else. The distance is divided by the eye width.
    """
    ones = np.ones((len(front.flat), 1))
    move = np.linalg.lstsq(np.hstack([front.flat, ones]), now.flat, rcond=None)[0]
    expected = np.append(front.tip, 1) @ move
    eye_width = np.linalg.norm(now.flat[3] - now.flat[0])
    return float(np.linalg.norm(now.tip - expected) / eye_width)


def measure(points):
    """From the face points (in pixels) return what the check needs, as a Face.

    Nose position is where the nose sits between the two sides of the face, from 0 to 1.
    """
    points = np.asarray(points, dtype=float)
    ear = (eye_aspect_ratio(points[RIGHT_EYE]) + eye_aspect_ratio(points[LEFT_EYE])) / 2
    side_a, side_b = points[FACE_SIDE_A][0], points[FACE_SIDE_B][0]
    nose = (points[NOSE_TIP][0] - side_a) / (side_b - side_a)
    flat = points[FLAT_POINTS]
    eyes, mouth = flat[:4].mean(axis=0), flat[4:].mean(axis=0)
    tall = np.linalg.norm(mouth - eyes) / np.linalg.norm(flat[3] - flat[0])
    return Face(ear, nose, tall, flat, points[NOSE_TIP])


class LivenessCheck:
    """Follows the challenge frame by frame. It has no camera code, so it is easy to test.

    Call update() once per frame. When `result` is no longer None the check is over:
    True means passed, False means failed (see `reason`).
    """

    def __init__(self, steps=None):
        if steps is None:
            steps = [random.choice(["blink", "left", "right"])]
        self.steps = list(steps)
        self.result = None
        self.reason = ""
        self.lowest_ear = 1.0       # for tuning: eyes most closed, as a share of normal
        self.best_popout = 0.0      # for tuning: largest nose pop-out while turned
        self.nose_range = [0.5, 0.5]    # for tuning: furthest nose positions seen
        self._restart()

    def _restart(self):
        """Forget all progress. Used at the start and when the face disappears."""
        self.done = 0               # how many steps are finished
        self.open_values = []       # (EAR, tall) readings used for calibration
        self.normal_ear = None
        self.normal_tall = None
        self.eyes_closed = False
        self.blinks = 0
        self.front = None           # latest front view, to compare a turned head with
        self.turn_count = 0
        self.lost_frames = 0

    @property
    def prompt(self):
        """What to show the user now."""
        if self.result is True:
            return "Liveness passed"
        if self.result is False:
            return self.reason
        step = self.steps[self.done]
        if self.normal_ear is None or (step != "blink" and self.front is None):
            return "Look straight at the camera"
        return PROMPTS[step]

    @property
    def progress(self):
        """How close the user came, to explain a check that ran out of time."""
        step = self.steps[min(self.done, len(self.steps) - 1)]
        if step == "blink":
            return (f"{self.blinks} of {BLINKS_NEEDED} blinks seen, eyes closed to "
                    f"{self.lowest_ear:.0%} of normal (needs below {CLOSED_FRACTION:.0%})")
        furthest, needed = ((self.nose_range[1], TURNED_LEFT) if step == "left"
                            else (self.nose_range[0], TURNED_RIGHT))
        return (f"nose position {furthest:.2f} (needs {needed}), "
                f"nose pop-out {self.best_popout:.2f} (needs {MIN_POPOUT})")

    def fail(self, reason):
        self.result, self.reason = False, reason

    def update(self, measurement):
        """`measurement` is a Face, or None if there is no single face."""
        if self.result is not None:
            return

        if measurement is None:
            self.lost_frames += 1
            if self.lost_frames > MAX_LOST_FRAMES:
                self._restart()     # stops one face being swapped for another half way
            return
        self.lost_frames = 0

        ear, nose = measurement.ear, measurement.nose
        facing_front = FRONT[0] <= nose <= FRONT[1]
        self.nose_range = [min(self.nose_range[0], nose), max(self.nose_range[1], nose)]

        if self.normal_ear is None:
            if facing_front:
                self.open_values.append((ear, measurement.tall))
            if len(self.open_values) >= CALIBRATION_FRAMES:
                # Median, so one blink during calibration does not spoil it.
                self.normal_ear, self.normal_tall = np.median(self.open_values, axis=0)
            return

        step = self.steps[self.done]
        if step == "blink":
            # A turned head also changes the EAR, so only count blinks seen from the front.
            tall_change = abs(measurement.tall / self.normal_tall - 1)
            if not facing_front or tall_change > MAX_TALL_CHANGE:
                self.eyes_closed = False    # turned or tilted, so this is not a blink
                return
            self.lowest_ear = min(self.lowest_ear, ear / self.normal_ear)
            if ear < CLOSED_FRACTION * self.normal_ear:
                self.eyes_closed = True
            elif self.eyes_closed and ear > OPEN_FRACTION * self.normal_ear:
                self.eyes_closed = False    # closed and then opened again = one blink
                self.blinks += 1
                if self.blinks == BLINKS_NEEDED:
                    self._next_step()
        elif facing_front:
            self.front = measurement  # a turn only counts if it starts from the front
            self.turn_count = 0
        elif self.front is not None:
            turned = "left" if nose >= TURNED_LEFT else "right" if nose <= TURNED_RIGHT else None
            if turned is None:
                return
            if turned != step:
                self.fail("You turned the wrong way. Please try again.")
                return
            popout = nose_popout(self.front, measurement)
            self.best_popout = max(self.best_popout, popout)
            self.turn_count = self.turn_count + 1 if popout >= MIN_POPOUT else 0
            if self.turn_count >= TURN_FRAMES:
                self._next_step()

    def _next_step(self):
        self.done += 1
        self.eyes_closed = False
        self.blinks = 0
        self.front = None
        self.turn_count = 0
        if self.done == len(self.steps):
            self.result = True


@contextmanager
def quiet():
    """Hide the many INFO lines MediaPipe prints while it starts and stops.

    They come from its C++ code, which writes straight to the error output (number 2), so we
    point that at nothing for a moment. Real problems still arrive as Python errors.
    """
    sys.stderr.flush()
    saved, nothing = os.dup(2), os.open(os.devnull, os.O_WRONLY)
    os.dup2(nothing, 2)
    try:
        yield
    finally:
        os.dup2(saved, 2)
        os.close(saved)
        os.close(nothing)


def load_landmarker():
    """Create MediaPipe's face point finder, downloading its model file the first time."""
    # Imported here because it is slow and the tests of the logic above do not need it.
    os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")   # only show warnings and errors
    from mediapipe.tasks.python import BaseOptions, vision

    if not MODEL_FILE.exists():
        MODEL_FILE.parent.mkdir(parents=True, exist_ok=True)
        print("Downloading the face landmark model (once)...")
        part = MODEL_FILE.with_suffix(".part")   # so a broken download is not kept
        urllib.request.urlretrieve(MODEL_URL, part)
        part.replace(MODEL_FILE)

    options = vision.FaceLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(MODEL_FILE)),
        running_mode=vision.RunningMode.VIDEO,
        num_faces=2,   # so that a second face is noticed
    )
    with quiet():
        return vision.FaceLandmarker.create_from_options(options)


def read_faces(landmarker, frame, timestamp_ms):
    """Measure one camera picture. Returns (number of faces, Face or None).

    The Face is only given when there is exactly one.
    """
    import mediapipe as mp

    rgb = np.ascontiguousarray(frame[:, :, ::-1])   # OpenCV is BGR, MediaPipe wants RGB
    image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    faces = landmarker.detect_for_video(image, timestamp_ms).face_landmarks
    if len(faces) != 1:
        return len(faces), None
    height, width = frame.shape[:2]
    # The points come as fractions of the picture size, so turn them into pixels.
    return 1, measure([(p.x * width, p.y * height) for p in faces[0]])


def read_face(landmarker, frame, timestamp_ms):
    """The same, but only the Face (or None)."""
    return read_faces(landmarker, frame, timestamp_ms)[1]


def is_live(face):
    """The passive check. `face` comes from InsightFace. A picture it cannot judge is not live."""
    return face.liveness.status == "ok" and face.liveness.is_live is True


def not_live_message(face):
    """Tell the user what to do about a face that did not pass is_live()."""
    if face.liveness.status != "ok":   # InsightFace needs some space around the face to judge it
        return "Your face is too close or too near the edge. Move back and stay in the middle."
    return "This does not look like a live face. Try better light and hold still."


def judge_pictures(before, during, after, find=find_one_face):
    """Check the three pictures of a session. `find` is only passed in by tests."""
    try:
        faces = [find(picture) for picture in (before, during, after)]
    except FaceError as error:
        return Session(error.reason, str(error))

    # Passive check on the two pictures that look straight at the camera. The lower one counts.
    front = [faces[0], faces[2]]
    scores = [face.liveness.live_score for face in front]
    live_score = None if None in scores else float(min(scores))
    for face in front:
        if not is_live(face):
            return Session("not_live", not_live_message(face), live_score)

    first, middle, last = [normalise(face.embedding) for face in faces]
    # For lists of length 1, multiplying and adding up gives the cosine similarity.
    if not min(first @ middle, first @ last) >= SAME_FACE_THRESHOLD:
        return Session("challenge_failed", "The face changed during the check.", live_score)
    return Session("ok", "Liveness passed", live_score, last)


def show(frame, text):
    """Show the camera picture to the user, mirrored, saying that the camera is on."""
    import cv2

    preview = cv2.flip(frame, 1)
    for row, line in enumerate(["CAMERA ON - pictures are not saved. Q = cancel", text], start=1):
        cv2.putText(preview, line, (10, 30 * row), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
    cv2.imshow("Face check", preview)


class Recording:
    """One liveness session, fed with one camera picture at a time.

    The webcam loop below and the web page (face/web_check.py) both use it, so they follow
    the same rules. There are three stages, each with its own time limit:
      look   : one face looks straight at the camera
      action : the user does the action
      return : the user looks straight again
    """

    def __init__(self, landmarker, check):
        self.landmarker, self.check = landmarker, check
        self.stage = "look"
        self.lost_frames = 0
        self.before = self.during = None
        self.start = self.deadline = None   # the clock starts with the first picture
        self.timestamp_ms = -1

    @property
    def prompt(self):
        """What to show the user now."""
        return "Look straight at the camera" if self.stage == "return" else self.check.prompt

    def add(self, frame, now):
        """Look at one picture taken at `now` (seconds).

        Returns None while the check goes on, a Session if it failed, or the pictures
        (before, during, after) when the user has done everything.
        """
        if self.start is None:
            self.start, self.deadline = now, now + LOOK_LIMIT
        check = self.check
        # MediaPipe needs every time to be later than the one before.
        self.timestamp_ms = max(int((now - self.start) * 1000), self.timestamp_ms + 1)
        count, face = read_faces(self.landmarker, frame, self.timestamp_ms)
        self.lost_frames = 0 if face else self.lost_frames + 1

        # Once the action has started the face must stay in view, or it could be swapped.
        if now > self.deadline or (self.stage != "look" and self.lost_frames > MAX_LOST_FRAMES):
            if count > 1:
                return Session("multiple_faces", "Only you should be in the picture.")
            if count == 0:
                return Session("no_face", "Your face was not in view.")
            return Session("challenge_failed", f"Time ran out at: {self.prompt} ({check.progress})")

        if self.stage == "look":
            check.update(face)
            if check.normal_ear is not None:
                self.before, self.stage, self.deadline = frame, "action", now + TIME_LIMIT
        elif self.stage == "action":
            check.update(face)
            if check.result is False:
                return Session("challenge_failed", check.reason)
            if check.result is True:
                self.stage, self.deadline = "return", now + RETURN_LIMIT
            elif face and check.turn_count <= 1:
                self.during = frame   # for a turn: just as it starts to count, before a full side view
        elif face and FRONT[0] <= face.nose <= FRONT[1] and face.ear > OPEN_FRACTION * check.normal_ear:
            return self.before, self.during, frame
        return None


def record_session(camera, landmarker, check):
    """Guide the user through the check on the webcam.

    Returns the pictures (before, during, after), or a Session if it failed.
    """
    import cv2

    recording = Recording(landmarker, check)
    while True:
        ok, frame = camera.read()
        if not ok:
            raise CameraError("No picture from the camera. Is it connected and not in use?")
        outcome = recording.add(frame, time.monotonic())
        if outcome is not None:
            return outcome
        show(frame, recording.prompt)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            return Session("challenge_failed", "Cancelled.")


def run_live_session(steps=None):
    """The whole liveness check on the webcam. Returns a Session.

    `steps` is only given when testing; normally the action is random.
    """
    import cv2

    load_model()   # slow the first time, so do it before the camera is on
    check = LivenessCheck(steps)
    landmarker = load_landmarker()
    camera = cv2.VideoCapture(0)
    try:
        outcome = record_session(camera, landmarker, check)
    finally:   # runs whatever happens, so the camera is never left on
        camera.release()
        cv2.destroyAllWindows()
        with quiet():
            landmarker.close()
    if isinstance(outcome, Session):
        return outcome
    return judge_pictures(*outcome)


if __name__ == "__main__":
    if len(sys.argv) > 2 or (len(sys.argv) == 2 and sys.argv[1] not in PROMPTS):
        sys.exit("Usage: python -m face.liveness [blink | left | right]")
    print("The camera will check that you are a live person. No picture is saved.")
    try:
        session = run_live_session(sys.argv[1:] or None)
    except CameraError as error:
        sys.exit(str(error))
    print(f"{session.reason} - {session.message}")
    print(f"live_score: {session.live_score}")


