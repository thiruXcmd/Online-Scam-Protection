"""
Parked web routes for the face module (enrollment and liveness). Not used by the app now.

To switch them on again, add these two lines to app/server.py after "app = Flask(...)":
    from face.app_parts.face_routes import face_routes
    app.register_blueprint(face_routes)

Privacy: camera pictures are only held in memory while they are checked. They are never
saved. Enrollment saves the encrypted embedding only (face/store.py).

The face is NOT matched against the enrolled one yet (E3-S3).
"""

import threading
import time
import uuid

import cv2
import numpy as np
from flask import Blueprint, current_app, jsonify, request

from face.antispoof import check_frames
from face.app_parts import liveness_log
from face.enroll import enroll
from face.liveness import TIME_LIMIT, LivenessCheck, load_landmarker, read_face

USER_ID = "demo_user"
SPOOF_EVERY = 5   # keep every 5th picture for the anti-spoofing model ...
SPOOF_KEEP = 5    # ... and judge the latest 5 of them

# A blueprint is a group of routes that can be plugged into a Flask app.
face_routes = Blueprint("face_routes", __name__)

# The one liveness check that is running (this demo has one user).
current = None
lock = threading.Lock()   # the check must see one picture at a time


def to_frame(data):
    """JPEG bytes from the browser -> the same kind of picture the webcam demos use."""
    frame = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR) if data else None
    if frame is None:
        raise ValueError("That was not a picture.")
    return frame


@face_routes.post("/api/enroll-face")
def enroll_face():
    frames = [to_frame(file.read()) for file in request.files.getlist("pictures")]
    return jsonify(enroll(USER_ID, frames))


@face_routes.post("/api/liveness/start")
def liveness_start():
    global current
    with lock:
        if current:
            current["landmarker"].close()
        current = {"id": uuid.uuid4().hex, "check": LivenessCheck(), "landmarker": load_landmarker(),
                   "start": None, "last_ms": -1,
                   "count": 0, "frames": [], "spoof": None}
        return jsonify(id=current["id"], prompt=current["check"].prompt)


@face_routes.post("/api/liveness/<check_id>/frame")
def liveness_frame(check_id):
    frame = to_frame(request.get_data())
    with lock:
        if not current or current["id"] != check_id:
            return jsonify(message="This check was replaced by a newer one."), 409
        check = current["check"]
        if current["start"] is None:            # the clock starts with the first picture
            current["start"] = time.monotonic()
        elapsed = time.monotonic() - current["start"]
        if check.result is None and elapsed > TIME_LIMIT:
            check.fail(f"Time ran out while waiting for: {check.prompt}")
        if check.result is None:
            # MediaPipe needs every time to be later than the one before.
            current["last_ms"] = max(int(elapsed * 1000), current["last_ms"] + 1)
            face = read_face(current["landmarker"], frame, current["last_ms"])
            check.update(face)
            if face is not None:
                if current["count"] % SPOOF_EVERY == 0:   # in memory only, never saved
                    current["frames"] = (current["frames"] + [frame])[-SPOOF_KEEP:]
                current["count"] += 1
        # Once the check is over, ask the anti-spoofing model (on trial: it decides nothing).
        if check.result is not None and current["spoof"] is None:
            try:
                current["spoof"] = check_frames(current["frames"])
            except Exception as problem:   # the trial model must not break the real check
                current_app.logger.warning("Anti-spoofing failed: %s", problem)
                current["spoof"] = []
            current["frames"] = []
        return jsonify(
            prompt=check.prompt,
            result=None if check.result is None else bool(check.result),
            spoof=current["spoof"],
            # Numbers for tuning, the same ones the webcam demo prints.
            eyes=round(float(check.lowest_ear), 2),
            popout=round(float(check.best_popout), 2),
            nose=[round(float(n), 2) for n in check.nose_range],
        )


liveness_log.add_routes(face_routes, lambda: current, lock)   # temporary testing aid
