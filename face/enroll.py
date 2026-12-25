"""
E3-S1: Enroll a user's face at sign-up.

Steps:
  1. The user agrees to the camera being used.
  2. A picture is taken each time the user presses SPACE, until there are 5 good ones.
     A picture is good if it has one face that is close enough, well lit, looks live, and
     is the same person as in the first picture. A bad one is not counted and the user is told why.
  3. Each good picture is turned into an embedding straight away (face/embedder.py).
  4. The embeddings are averaged, scaled to length 1 again, encrypted and saved.

The pictures are never saved. They exist only in memory while they are being checked.
Averaging helps because one odd picture then matters less.

Run from the project root:
    venv\\Scripts\\python -m face.enroll your_name
    venv\\Scripts\\python -m face.enroll your_name delete

Limit: only the passive liveness check is used here (no blink or head turn), so a good fake
that fools it could be enrolled.
"""

import sys

import cv2
import numpy as np

from face.config import BRIGHTNESS_RANGE, ENROLL_PICTURES, MATCH_THRESHOLD, MIN_FACE_WIDTH
from face.embedder import FaceError, find_one_face, normalise
from face.liveness import CameraError, is_live, not_live_message
from face.store import delete_embedding, load_embedding, save_embedding

CONSENT_TEXT = f"""FACE ENROLLMENT
- The camera turns on and takes {ENROLL_PICTURES} pictures of your face, each when you press SPACE.
- They are turned into numbers that describe your face. Only these are saved, encrypted.
- The pictures themselves are never saved.
- When you are verified later, the camera turns on again and you see it on the screen.
- Everything runs on this computer. One library (Google's MediaPipe, used for the blink and
  head-turn check) sends usage statistics to Google, but not your pictures.
- You can delete your face data at any time."""


def check_quality(frame, face):
    """Raise FaceError if the face is too small, too dark or too bright."""
    x1, y1, x2, y2 = np.maximum(face.bbox, 0).astype(int)   # the box around the face
    if x2 - x1 < MIN_FACE_WIDTH:
        raise FaceError("poor_quality", "You are too far away. Come closer.")
    brightness = cv2.cvtColor(frame[y1:y2, x1:x2], cv2.COLOR_BGR2GRAY).mean()
    if brightness < BRIGHTNESS_RANGE[0]:
        raise FaceError("poor_quality", "Your face is too dark. Find more light.")
    if brightness > BRIGHTNESS_RANGE[1]:
        raise FaceError("poor_quality", "Your face is too bright. Avoid strong light.")


def good_embedding(frame):
    """Turn a picture into an embedding, but only if it is good enough to enroll with."""
    face = find_one_face(frame)
    check_quality(frame, face)
    if not is_live(face):
        raise FaceError("not_live", not_live_message(face))
    return normalise(face.embedding)


def add_picture(frame, embeddings, embed=good_embedding):
    """Add this picture's embedding to the list, or raise FaceError if it is not usable.

    `embed` is only passed in by tests; the app leaves it out.
    """
    embedding = embed(frame)
    # For lists of length 1, multiplying and adding up gives the cosine similarity.
    if embeddings and embedding @ embeddings[0] < MATCH_THRESHOLD:
        raise FaceError("different_person", "This does not look like the first picture.")
    embeddings.append(embedding)


def save_average(user_id, embeddings):
    save_embedding(user_id, normalise(np.mean(embeddings, axis=0)))


def enroll(user_id, frames, embed=good_embedding):
    """Enroll from pictures already taken (used by the web page).

    Returns {"ok": True/False, "message": ...}. Saves only if every picture is usable.
    """
    if len(frames) < ENROLL_PICTURES:
        return {"ok": False, "message": f"{ENROLL_PICTURES} pictures are needed."}

    embeddings = []
    for number, frame in enumerate(frames, start=1):
        try:
            add_picture(frame, embeddings, embed)
        except FaceError as error:
            return {"ok": False, "message": f"Picture {number}: {error}"}

    save_average(user_id, embeddings)
    return {"ok": True, "message": "Face enrolled. The pictures were not saved."}


def delete_user(user_id):
    """Delete everything the face module knows about this user. False if there was nothing."""
    return delete_embedding(user_id)


def ask_consent():
    print(CONSENT_TEXT)
    return input("Do you agree? (y/n): ").strip().lower() == "y"


def capture_from_webcam(embed=good_embedding, wanted=ENROLL_PICTURES):
    """Collect `wanted` embeddings from the webcam. Returns an empty list if the user presses Q."""
    camera = cv2.VideoCapture(0)
    embeddings, message = [], "Look at the camera"
    try:
        while len(embeddings) < wanted:
            ok, frame = camera.read()
            if not ok:
                raise CameraError("No picture from the camera. Is it connected and not in use?")

            preview = cv2.flip(frame, 1)   # mirror view; the picture we check is not mirrored
            lines = ["CAMERA ON - pictures are not saved",
                     f"Good pictures: {len(embeddings)} of {wanted}. SPACE = take, Q = cancel",
                     message]
            for row, text in enumerate(lines, start=1):
                cv2.putText(preview, text, (10, 28 * row), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            cv2.imshow("Face camera", preview)

            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                return []
            if key == ord(" "):
                try:
                    add_picture(frame, embeddings, embed)
                    message = "Good. Move your head a little and take the next one"
                except FaceError as error:
                    message = str(error)
        return embeddings
    finally:   # runs whatever happens, so the camera is never left on
        camera.release()
        cv2.destroyAllWindows()


def enroll_from_webcam(user_id):
    """The whole enrollment: consent, camera, save. Returns a message for the user."""
    # Also stops here if the user id is not allowed, before the camera is turned on.
    already_enrolled = load_embedding(user_id) is not None

    if not ask_consent():
        return "Cancelled. The camera was not used."
    if already_enrolled and input("Already enrolled. Replace it? (y/n): ").strip().lower() != "y":
        return "Cancelled. Your old face data is unchanged."

    print("Opening the camera. The first picture takes a few seconds to check.")
    embeddings = capture_from_webcam()
    if not embeddings:
        return "Cancelled. Nothing was saved."
    save_average(user_id, embeddings)
    return "Face enrolled. The pictures were not saved."


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3) or sys.argv[2:] not in ([], ["delete"]):
        sys.exit("Usage: python -m face.enroll your_name [delete]")
    try:
        if len(sys.argv) == 3:
            print("Deleted." if delete_user(sys.argv[1]) else "This user has no face data.")
        else:
            print(enroll_from_webcam(sys.argv[1]))
    except (CameraError, ValueError) as error:
        sys.exit(str(error))
