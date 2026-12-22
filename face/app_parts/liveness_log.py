"""
TEMPORARY testing aid: keeps a list of liveness tries, to get real counts for E3-S2.

One row per try in data/liveness_log.csv (not in Git): what was in front of the camera,
pass or fail, and the tuning numbers. No pictures and nothing about the face itself.

To remove it: delete this file and LivenessLog.jsx, remove the
two "liveness_log" lines in face_routes.py, use <LivenessCamera /> in TestLab.jsx again, and
delete the log test in test_face_routes.py.
"""

import csv
from datetime import datetime
from pathlib import Path

from flask import jsonify, request

LOG_FILE = Path("data/liveness_log.csv")
KINDS = ["live person", "printed photo", "screen replay"]
COLUMNS = ["time", "kind", "result", "reason", "steps", "eyes", "popout", "nose_min", "nose_max",
           "spoof_real", "spoof_checked", "spoof_scores"]


def read_rows():
    if not LOG_FILE.exists():
        return []
    with LOG_FILE.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def says_real(row):
    """True if the anti-spoofing model called most of the pictures real."""
    checked = int(row.get("spoof_checked") or 0)
    return checked > 0 and int(row["spoof_real"]) * 2 > checked


def summary():
    """For each kind of thing shown: how many tries each of the two checks accepted."""
    rows = read_rows()
    return [{"kind": kind,
             "tries": sum(row["kind"] == kind for row in rows),
             "passed": sum(row["kind"] == kind and row["result"] == "pass" for row in rows),
             "judged": sum(row["kind"] == kind and int(row.get("spoof_checked") or 0) > 0 for row in rows),
             "real": sum(row["kind"] == kind and says_real(row) for row in rows)}
            for kind in KINDS]


def add_routes(app, get_current, lock):
    """`get_current` returns the server's latest liveness check."""

    @app.get("/api/liveness/log")
    def show_log():
        return jsonify(summary())

    @app.post("/api/liveness/<check_id>/log")
    def save_try(check_id):
        kind = request.get_json().get("kind")
        if kind not in KINDS:
            raise ValueError("Unknown kind of test.")
        with lock:
            current = get_current()
            # The result and numbers come from the server's own check, not from the browser.
            if not current or current["id"] != check_id or current["check"].result is None:
                raise ValueError("That check is not finished, or a newer one has started.")
            if current.get("logged"):
                raise ValueError("That try is already saved.")
            check = current["check"]
            scores = current.get("spoof") or []
            rows = read_rows() + [{
                "time": datetime.now().isoformat(timespec="seconds"),
                "kind": kind,
                "result": "pass" if check.result else "fail",
                "reason": "" if check.result else check.reason,
                "steps": " then ".join(check.steps),
                "eyes": round(float(check.lowest_ear), 2),
                "popout": round(float(check.best_popout), 2),
                "nose_min": round(float(check.nose_range[0]), 2),
                "nose_max": round(float(check.nose_range[1]), 2),
                "spoof_real": sum(score > 0 for score in scores),
                "spoof_checked": len(scores),
                "spoof_scores": " ".join(f"{score:+.2f}" for score in scores),
            }]
            LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
            # The whole file is written again, so older rows get any new columns (left empty).
            with LOG_FILE.open("w", newline="", encoding="utf-8") as file:
                writer = csv.DictWriter(file, COLUMNS)
                writer.writeheader()
                writer.writerows(rows)
            current["logged"] = True
            return jsonify(summary())
