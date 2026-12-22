"""
Small backend so the React app can test the real Python modules (first part of E5-S2).

It only passes data between the browser and the modules; the checks themselves are in
phishing/ and fraud/. The face routes are parked in face/app_parts/ until E3 is picked again.

Run from the project root, then start the front end with "npm run dev" in app/frontend:
    venv\\Scripts\\python -m app.server

Limits: a demo for one person on this computer. No login, so do not put it on a network.
"""

from datetime import datetime, timedelta

from flask import Flask, jsonify, request

from fraud.predict import predict
from phishing.predict import check_link

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024   # refuse huge uploads


@app.before_request
def only_from_our_app():
    # Another website open in the same browser cannot add this header, so it cannot
    # send requests to this server behind the user's back.
    if request.method == "POST" and request.headers.get("X-Demo") != "1":
        return jsonify(message="Not allowed."), 403


@app.errorhandler(ValueError)
def bad_input(error):
    return jsonify(message=str(error)), 400


@app.post("/api/check-url")
def check_url():
    url = str(request.get_json().get("url", "")).strip()
    if not url:
        raise ValueError("Enter a link.")
    return jsonify(check_link(url))   # reads the text only, never opens the link


@app.post("/api/score-transaction")
def score_transaction():
    data = request.get_json()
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


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
