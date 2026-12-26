"""
The face check for the web app: the same check as face/verify.py, but the pictures come from
the browser one by one instead of from a webcam window.

    check = WebFaceCheck("demo_user")
    check.add(picture)      # None = go on (show check.prompt), otherwise (result, message)
    check.close()

Pictures are only held in memory while the check runs. Nothing is saved.

Limit: we have to believe that the browser sends real camera pictures. A virtual camera, or a
changed browser, can feed in a prepared video. Only the liveness checks stand against that.
"""

import time
import uuid

import cv2
import numpy as np

from face.liveness import LivenessCheck, Recording, Session, judge_pictures, load_landmarker, quiet
from face.verify import verify


def to_picture(data):
    """JPEG bytes from the browser -> a picture as OpenCV uses it."""
    picture = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR) if data else None
    if picture is None:
        raise ValueError("That was not a picture.")
    return picture


class WebFaceCheck:
    def __init__(self, user_id):
        self.id = uuid.uuid4().hex   # so that pictures of an older check are not mixed in
        self.user_id = user_id
        self.landmarker = load_landmarker()
        self.recording = Recording(self.landmarker, LivenessCheck())

    @property
    def prompt(self):
        return self.recording.prompt

    @property
    def action_shown(self):
        """True once the user knows which action was chosen. From then on, stopping counts as a
        failed try. Otherwise someone with a recorded video could restart until it fits."""
        return self.recording.stage != "look"

    def add(self, picture):
        """Returns None while the check goes on, then (result of verify(), message for the user)."""
        outcome = self.recording.add(picture, time.monotonic())
        if outcome is None:
            return None
        live = outcome if isinstance(outcome, Session) else judge_pictures(*outcome)
        result = verify(self.user_id, session=lambda: live)
        message = live.message
        if result["reason"] == "no_match":
            message = "Your face does not match the one you set up. Try better light."
        elif result["reason"] == "not_enrolled":
            message = "No face is set up."
        return result, message

    def close(self):
        with quiet():
            self.landmarker.close()
