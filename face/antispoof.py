"""
Anti-spoofing: a trained model (MiniFASNet, through DeepFace) looks at a camera picture and
says whether it is a real face or a photo / screen. The user does not have to do anything.

It is ON TRIAL: its answer is shown and logged next to the liveness check but does not
change pass or fail, until tests with real people, photos and replays show how good it is.

Pictures are only held in memory and are not saved. The first use downloads the model
(a few MB). Needs PyTorch.

Limits: it can be wrong both ways, especially in poor light, with another camera, or with a
kind of screen or print unlike its training data. It does not say WHO the person is.
"""

import sys

DETECTOR = "yunet"   # small, fast face finder

# DeepFace prints emoji, which crashes a Windows console that cannot show them.
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(errors="replace")


def check_frames(frames):
    """Judge each picture. Returns a list of scores, one per picture with exactly one face.

    A score is the model's confidence from 0 to 1: positive = "real", negative = "fake".
    """
    # Imported here because loading TensorFlow and PyTorch takes several seconds.
    from deepface import DeepFace
    from deepface.modules.exceptions import FaceNotDetected

    scores = []
    for frame in frames:
        try:
            faces = DeepFace.extract_faces(frame, detector_backend=DETECTOR, anti_spoofing=True)
        except FaceNotDetected:
            continue
        if len(faces) == 1:
            confidence = float(faces[0]["antispoof_score"])
            scores.append(round(confidence if faces[0]["is_real"] else -confidence, 2))
    return scores
