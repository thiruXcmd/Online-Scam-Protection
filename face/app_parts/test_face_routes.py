"""Tests for the parked face routes. Run: venv\\Scripts\\python -m pytest face"""

import cv2
import numpy as np

from app.server import bad_input
from face.app_parts import face_routes as server
from face.app_parts import liveness_log
from flask import Flask

HEADERS = {"X-Demo": "1"}

# A small app with only the face routes, because the real one does not use them now.
app = Flask(__name__)
app.register_blueprint(server.face_routes)
app.register_error_handler(ValueError, bad_input)


def blank_jpeg():
    return cv2.imencode(".jpg", np.zeros((480, 640, 3), np.uint8))[1].tobytes()


def test_blank_picture_does_not_pass_liveness():
    client = app.test_client()
    check_id = client.post("/api/liveness/start", headers=HEADERS).get_json()["id"]
    reply = client.post(f"/api/liveness/{check_id}/frame", data=blank_jpeg(), headers=HEADERS).get_json()
    assert reply["result"] is None
    assert reply["prompt"] == "Look straight at the camera"


def test_bad_picture_is_refused():
    client = app.test_client()
    check_id = client.post("/api/liveness/start", headers=HEADERS).get_json()["id"]
    reply = client.post(f"/api/liveness/{check_id}/frame", data=b"hello", headers=HEADERS)
    assert reply.status_code == 400


def test_liveness_try_is_logged_once(tmp_path, monkeypatch):
    monkeypatch.setattr(liveness_log, "LOG_FILE", tmp_path / "log.csv")   # not the real log
    client = app.test_client()
    check_id = client.post("/api/liveness/start", headers=HEADERS).get_json()["id"]
    url, body = f"/api/liveness/{check_id}/log", {"kind": "printed photo"}
    assert client.post(url, json=body, headers=HEADERS).status_code == 400   # not finished yet

    server.current["check"].fail("Time ran out.")
    rows = client.post(url, json=body, headers=HEADERS).get_json()
    assert rows[1] == {"kind": "printed photo", "tries": 1, "passed": 0, "judged": 0, "real": 0}
    assert client.post(url, json=body, headers=HEADERS).status_code == 400   # only once


def test_antispoof_skips_a_picture_with_no_face():
    frame = np.zeros((480, 640, 3), np.uint8)
    assert server.check_frames([frame]) == []
