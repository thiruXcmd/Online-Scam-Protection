"""
E5-S2: The backend. The React app talks to the Python modules through these addresses.

  POST /api/check-url           is this link safe?
  POST /api/score-transaction   the fraud model alone (Test lab tab)
  POST /api/decide              a new payment (needs the PIN): approve, verify or block
  POST /api/verify              one typed one-time code
  POST /api/verify-face/start, /api/verify-face/<session>/picture    the face check of a payment
  POST /api/verify-face/skip    use the code instead
  POST /api/enroll-face/start, /api/enroll-face/<session>/picture    set up the face (needs the PIN)
  POST /api/delete-face         delete the face data (needs the PIN)
  POST /api/it-was-me, /api/it-wasnt-me, /api/cancel    answers for a waiting payment
  POST /api/reset-account       new password and PIN after a freeze
  POST /api/travel-mode         set or clear the travel dates
  POST /api/balance             the balance (needs the PIN)
  POST /api/scan-qr             read a QR code from a camera picture
  GET  /api/qr?text=...         draw a QR code
  GET  /api/dashboard           counts and the decision log

It only passes data along: the payment steps are in app/bank.py, the checks in phishing/, fraud/,
face/ and engine/. Camera pictures are only held in memory while they are checked, never saved.

Run from the project root, then start the front end with "npm run dev" in app/frontend:
    venv\\Scripts\\python -m app.server

Limits: a demo for one person on this computer. No login, so do not put it on a network.
"""

import threading
from datetime import datetime, timedelta

from flask import Flask, Response, jsonify, request

from app.bank import DemoBank
from app.decision_log import DecisionLog
from app.qr import make_qr, read_qr, understand
from face.embedder import load_model
from face.web_check import to_picture
from fraud.predict import predict
from phishing.predict import check_link

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024   # refuse huge uploads

bank = None   # made at the bottom, when the server really starts, so tests never touch the saved log
lock = threading.Lock()   # one payment step at a time, so money cannot be spent twice


@app.before_request
def only_from_our_app():
    # Another website open in the same browser cannot add this header, so it cannot
    # send requests to this server behind the user's back.
    if request.method == "POST" and request.headers.get("X-Demo") != "1":
        return jsonify(message="Not allowed."), 403


def body():
    """The JSON sent by the app, which must be an object like {"amount": 500}."""
    data = request.get_json()
    if not isinstance(data, dict):
        raise ValueError("Send a JSON object.")
    return data


@app.errorhandler(ValueError)
def bad_input(error):
    return jsonify(message=str(error)), 400


@app.post("/api/check-url")
def check_url():
    url = str(body().get("url", "")).strip()
    if not url:
        raise ValueError("Enter a link.")
    return jsonify(check_link(url))   # reads the text only, never opens the link


@app.post("/api/score-transaction")
def score_transaction():
    data = body()
    # Made-up past for the test user: daily payments from Chennai to 3 friends.
    home = {"city": "Chennai", "country": "India", "lat": 13.08, "lon": 80.27,
            "ip_lat": 13.08, "ip_lon": 80.27, "device_id": "my-phone"}
    now = datetime.now()
    history = [{**home, "time": now - timedelta(days=d), "amount": 40000 + 1000 * (d % 5),
                "receiver_id": f"friend-{d % 3}"} for d in range(int(data["history"]), 0, -1)]
    payment = {**home, "time": now, "amount": float(data["amount"]),
               "receiver_id": str(data["receiver"]),
               "device_id": "new-phone" if data.get("newDevice") else "my-phone"}
    return jsonify(score=predict(payment, history, "Chennai"))


@app.post("/api/decide")
def decide_payment():
    with lock:
        return jsonify(bank.pay(body(), datetime.now()))


@app.post("/api/verify")
def verify():
    data = body()
    with lock:
        return jsonify(bank.verify(data.get("id"), data.get("answer", ""), datetime.now()))


@app.post("/api/verify-face/start")
def verify_face_start():
    data = body()
    load_model()   # slow the first time, so not inside the lock and before the camera is on
    with lock:
        return jsonify(bank.start_face(data.get("id"), datetime.now()))


@app.post("/api/verify-face/<session>/picture")
def verify_face_picture(session):
    picture = to_picture(request.get_data())
    with lock:
        return jsonify(bank.face_picture(session, picture, datetime.now()))


@app.post("/api/verify-face/skip")
def verify_face_skip():
    with lock:
        return jsonify(bank.skip_face(body().get("id"), datetime.now()))


@app.post("/api/enroll-face/start")
def enroll_face_start():
    data = body()
    load_model()
    with lock:
        return jsonify(bank.start_enroll(data.get("pin", ""), datetime.now()))


@app.post("/api/enroll-face/<session>/picture")
def enroll_face_picture(session):
    picture = to_picture(request.get_data())
    with lock:
        return jsonify(bank.enroll_picture(session, picture, datetime.now()))


@app.post("/api/delete-face")
def delete_face():
    with lock:
        return jsonify(bank.delete_face(body().get("pin", ""), datetime.now()))


@app.post("/api/it-was-me")
def it_was_me():
    with lock:
        return jsonify(bank.it_was_me(body().get("id"), datetime.now()))


@app.post("/api/it-wasnt-me")
def it_wasnt_me():
    with lock:
        return jsonify(bank.it_wasnt_me(body().get("id"), datetime.now()))


@app.post("/api/cancel")
def cancel():
    with lock:
        return jsonify(bank.cancel(body().get("id"), datetime.now()))


@app.post("/api/reset-account")
def reset_account():
    data = body()
    with lock:
        return jsonify(bank.reset(data.get("password", ""), data.get("pin", "")))


@app.post("/api/travel-mode")
def travel_mode():
    data = body()
    with lock:
        return jsonify(bank.set_travel(data.get("from"), data.get("to"), datetime.now()))


@app.post("/api/balance")
def balance():
    with lock:
        return jsonify(bank.show_balance(body().get("pin", ""), datetime.now()))


@app.post("/api/scan-qr")
def scan_qr():
    text = read_qr(to_picture(request.get_data()))
    if not text:
        return jsonify(kind="none")
    found = understand(text)
    if found["kind"] == "link":            # a link in a QR code is checked like any other link
        found.update(check_link(found["url"]))
    return jsonify(found)


@app.get("/api/qr")
def draw_qr():
    text = request.args.get("text", "")
    if not 0 < len(text) <= 300:
        raise ValueError("Give a text of 1 to 300 characters.")
    return Response(make_qr(text), mimetype="image/png")


@app.get("/api/dashboard")
def dashboard():
    with lock:
        return jsonify(bank.dashboard(datetime.now()))


if __name__ == "__main__":
    bank = DemoBank(datetime.now(), DecisionLog())
    app.run(host="127.0.0.1", port=5000)
