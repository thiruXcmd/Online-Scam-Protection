"""Tests for the QR codes. Run: venv\\Scripts\\python -m pytest app"""

import cv2
import numpy as np
import pytest

from app import server
from app.qr import make_qr, read_qr, understand

HEADERS = {"X-Demo": "1"}


def picture_of(text):
    return cv2.imdecode(np.frombuffer(make_qr(text), np.uint8), cv2.IMREAD_COLOR)


def test_a_code_can_be_made_and_read_again():
    text = "safepay://pay?pa=ravi@demobank&pn=Ravi%20Kumar&am=500"
    assert read_qr(picture_of(text)) == text
    assert understand(text) == {"kind": "pay", "receiver": "ravi@demobank", "name": "Ravi Kumar", "amount": 500}


def test_a_picture_without_a_code_gives_nothing():
    assert read_qr(np.full((480, 640, 3), 128, np.uint8)) == ""


@pytest.mark.parametrize("amount", ["", "-5", "0", "nan", "inf", "abc"])
def test_a_strange_amount_is_ignored(amount):
    assert understand(f"safepay://pay?pa=x@demobank&am={amount}")["amount"] is None


@pytest.mark.parametrize("text", ["hello", "", "safepay://pay", "safepay://pay?pa=", "tel:12345", "http://["])
def test_other_text_is_unknown(text):
    assert understand(text) == {"kind": "unknown"}


def scan(data):
    return server.app.test_client().post("/api/scan-qr", data=data, headers=HEADERS)


def test_a_link_in_a_code_goes_to_the_scanner_and_is_not_opened():
    reply = scan(make_qr("http://192.0.2.10/demobank-login")).get_json()
    assert reply["kind"] == "link" and reply["action"] in ("warn", "block")


def test_scan_address_answers():
    assert scan(make_qr("safepay://pay?pa=a@b")).get_json()["receiver"] == "a@b"
    assert scan(cv2.imencode(".jpg", np.zeros((50, 50, 3), np.uint8))[1].tobytes()).get_json() == {"kind": "none"}
    assert scan(b"hello").status_code == 400
    image = server.app.test_client().get("/api/qr?text=hello")
    assert image.mimetype == "image/png" and read_qr(cv2.imdecode(np.frombuffer(image.data, np.uint8), 1)) == "hello"
    assert server.app.test_client().get("/api/qr").status_code == 400
