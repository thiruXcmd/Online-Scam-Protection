"""
E3-S2: Liveness check, so that a photo or a replayed video is not accepted as a person.

The user is asked to do two things, in a random order:
  1. blink
  2. turn their head to one side (left or right, chosen at random)

A printed photo cannot blink. A recorded video can, but it does not know which side will
be asked for, and turning the wrong way fails the check.

Moving a photo can imitate both actions (tilting it squashes the eyes), so two more things
are checked, using the fact that a photo is flat and a head is not:
  - while blinking, the face as a whole must not get shorter or taller
  - while turning, the nose tip must move differently from the eyes and mouth ("pop-out")

MediaPipe Face Mesh (its "Face Landmarker") finds 478 points on the face. We use:
  - 6 points around each eye for the Eye Aspect Ratio (EAR): eye height / eye width.
    It drops sharply when the eye closes.
  - the nose tip and the two sides of the face, to see which way the head is turned.

Run the webcam demo from the project root (Q cancels):
    venv\\Scripts\\python -m face.liveness
For testing with a photo, this always asks for the head turn before the blink:
    venv\\Scripts\\python -m face.liveness turn-first
No picture is saved. The first run downloads the landmark model (about 4 MB) into data/.

Limits: a video that happens to turn the correct way can pass (about 1 chance in 2), and a
live deepfake can follow the instructions. A bent or curved photo may still pass. Poor light
and glasses can cause false rejects.
"""

import random
import sys
import time
import urllib.request
from collections import namedtuple
from pathlib import Path

import numpy as np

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

# Settings. They are starting values; tune them after testing with real people.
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
TIME_LIMIT = 20            # seconds

PROMPTS = {
    "blink": "Please blink",
    "left": "Turn your head to your LEFT",
    "right": "Turn your head to your RIGHT",
}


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
            steps = ["blink", random.choice(["left", "right"])]
            random.shuffle(steps)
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
                self._next_step()   # closed and then opened again = one blink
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
        self.front = None
        self.turn_count = 0
        if self.done == len(self.steps):
            self.result = True


def load_landmarker():
    """Create MediaPipe's face point finder, downloading its model file the first time."""
    # Imported here because it is slow and the tests of the logic above do not need it.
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
    return vision.FaceLandmarker.create_from_options(options)


def read_face(landmarker, frame, timestamp_ms):
    """Measure one camera picture. Returns a Face, or None unless there is exactly one."""
    import mediapipe as mp

    rgb = np.ascontiguousarray(frame[:, :, ::-1])   # OpenCV is BGR, MediaPipe wants RGB
    image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    faces = landmarker.detect_for_video(image, timestamp_ms).face_landmarks
    if len(faces) != 1:
        return None
    height, width = frame.shape[:2]
    # The points come as fractions of the picture size, so turn them into pixels.
    return measure([(p.x * width, p.y * height) for p in faces[0]])


def run_webcam_check(steps=None):
    """Run the challenge on the webcam. Returns (passed, message).

    `steps` is only given when testing; normally the order and side are random.
    """
    import cv2

    landmarker = load_landmarker()
    camera = cv2.VideoCapture(0)
    if not camera.isOpened():
        return False, "No camera found."

    check = LivenessCheck(steps)
    start = time.monotonic()
    timestamp_ms = -1
    while check.result is None:
        ok, frame = camera.read()
        if not ok:
            check.fail("The camera stopped sending pictures.")
            break
        elapsed = time.monotonic() - start
        if elapsed > TIME_LIMIT:
            check.fail(f"Time ran out while waiting for: {check.prompt}")
            break

        # Measure the picture as the camera sees it, but show it mirrored to the user.
        # MediaPipe needs every time to be later than the one before.
        timestamp_ms = max(int(elapsed * 1000), timestamp_ms + 1)
        check.update(read_face(landmarker, frame, timestamp_ms))
        preview = cv2.flip(frame, 1)
        cv2.putText(preview, check.prompt, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        cv2.imshow("Liveness check", preview)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            check.fail("Cancelled.")

    camera.release()
    cv2.destroyAllWindows()
    landmarker.close()
    print(f"For tuning: eyes closed to {check.lowest_ear:.0%} of normal, "
          f"nose pop-out {check.best_popout:.2f}, nose position "
          f"{check.nose_range[0]:.2f} to {check.nose_range[1]:.2f} "
          f"(a turn needs {TURNED_RIGHT} or {TURNED_LEFT})")
    return check.result, check.prompt


if __name__ == "__main__":
    print("The camera will check that you are a live person. No picture is saved.")
    steps = None
    if "turn-first" in sys.argv:
        steps = [random.choice(["left", "right"]), "blink"]
    passed, message = run_webcam_check(steps)
    print("PASS" if passed else "FAIL", "-", message)
