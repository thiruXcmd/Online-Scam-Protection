"""
QR codes for the demo app: make one, read one from a camera picture, and say what is in it.

A pay code is a short text, in the same style as real UPI codes:
    safepay://pay?pa=ravi@demobank&pn=Ravi&am=500      (pa = who, pn = name, am = amount)

A QR code is only text, so anyone can print one. Two scams this matters for:
  - the code holds a web link: the text goes to our link scanner and is never opened
  - the code holds another person's ID: the name in it proves nothing, so the app shows the ID too

OpenCV does the drawing and reading. Pictures are only held in memory.
"""

import math
from urllib.parse import parse_qs, urlsplit

import cv2


def make_qr(text):
    """Text -> a QR code as PNG bytes."""
    small = cv2.QRCodeEncoder.create().encode(text)      # one pixel per square
    big = cv2.resize(small, None, fx=8, fy=8, interpolation=cv2.INTER_NEAREST)
    big = cv2.copyMakeBorder(big, 32, 32, 32, 32, cv2.BORDER_CONSTANT, value=255)   # readers need a white edge
    return cv2.imencode(".png", big)[1].tobytes()


def read_qr(picture):
    """The text in the QR code of a picture, or "" if there is none."""
    try:
        return cv2.QRCodeDetector().detectAndDecode(picture)[0]
    except cv2.error:      # some blurred pictures confuse OpenCV; the next one will do
        return ""


def understand(text):
    """Say what the text of a code is: {"kind": "pay" | "link" | "unknown", ...}."""
    try:
        parts = urlsplit(text.strip())
    except ValueError:
        return {"kind": "unknown"}
    if parts.scheme in ("http", "https"):
        return {"kind": "link", "url": text.strip()}
    if parts.scheme in ("safepay", "upi") and parts.netloc == "pay":
        values = {key: value[0].strip() for key, value in parse_qs(parts.query).items()}
        receiver = values.get("pa", "")
        if 0 < len(receiver) <= 100:
            return {"kind": "pay", "receiver": receiver, "name": values.get("pn", "")[:40],
                    "amount": to_amount(values.get("am"))}
    return {"kind": "unknown"}


def to_amount(text):
    """The amount in the code, or None if there is none or it makes no sense."""
    try:
        amount = float(text)
    except (TypeError, ValueError):
        return None
    return amount if math.isfinite(amount) and amount > 0 else None
