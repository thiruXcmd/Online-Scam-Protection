"""
E3-S3: Is this a live person, and is it the enrolled user?

First the liveness check (face/liveness.py). Only if it passes is the face matched, using the
last picture of the same live session.

For the match, the new picture's embedding is compared with the saved one using cosine similarity: how much
the two lists of numbers point in the same direction (1 = same, near 0 = unrelated).
At or above MATCH_THRESHOLD (face/config.py) it counts as the same person.

The answer is always a dictionary:
    passed      True or False
    similarity  the cosine similarity, or None if no comparison was made
    live_score  the liveness score, or None if liveness was not checked
    reason      ok, no_face, multiple_faces, not_live, challenge_failed, no_match, not_enrolled

Retries, one-time codes and PINs are not handled here. The decision engine does that,
using the reason.

Run it on the webcam from the project root (enroll first):
    venv\\Scripts\\python -m face.verify your_name
"""

import sys

import numpy as np

from face.config import MATCH_THRESHOLD
from face.embedder import FaceError, get_embedding
from face.liveness import CameraError, run_live_session
from face.store import load_embedding


def make_result(reason, similarity=None, live_score=None):
    """Build the answer. Only the reason "ok" means passed."""
    return {"passed": reason == "ok", "similarity": similarity, "live_score": live_score,
            "reason": reason}


def cosine_similarity(a, b):
    """From -1 to 1. Dividing by the lengths means only the direction counts."""
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))


def match_embedding(user_id, embedding):
    """Compare an embedding with the user's saved one. Does NOT check liveness."""
    saved = load_embedding(user_id)
    if saved is None:
        return make_result("not_enrolled")
    similarity = cosine_similarity(saved, embedding)
    return make_result("ok" if similarity >= MATCH_THRESHOLD else "no_match", similarity)


def match_picture(user_id, picture, embed=get_embedding):
    """The same, starting from a picture. `embed` is only passed in by tests."""
    try:
        return match_embedding(user_id, embed(picture))
    except FaceError as error:
        return make_result(error.reason)   # no_face or multiple_faces


def verify(user_id, session=run_live_session):
    """The full check on the webcam: liveness, then match. This is the one to use for payments.

    `session` runs the liveness check. The web page (face/web_check.py) and the tests pass in
    their own; everyone else leaves it out and uses the webcam.
    """
    if load_embedding(user_id) is None:
        return make_result("not_enrolled")   # the camera is not even turned on
    live = session()
    if live.reason != "ok":
        return make_result(live.reason, live_score=live.live_score)
    return {**match_embedding(user_id, live.embedding), "live_score": live.live_score}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python -m face.verify your_name")
    print("The camera will turn on to check that it is you. No picture is saved.")
    try:
        print(verify(sys.argv[1]))
    except (CameraError, ValueError) as error:
        sys.exit(str(error))
