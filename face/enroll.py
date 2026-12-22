"""
E3-S1: Enroll a user's face at sign-up.

Steps:
  1. The user agrees to the camera being used.
  2. A few pictures are taken, each one only when the user presses SPACE.
  3. Each picture is turned into an embedding (512 numbers) by FaceNet, through DeepFace.
  4. The embeddings are averaged, encrypted and saved. The pictures are never saved;
     they exist only in memory and are gone when the program ends.

If any picture has no face, or more than one, nothing is saved.

Run the webcam demo from the project root:
    venv\\Scripts\\python -m face.enroll your_name
The first run downloads the face models (about 90 MB) to your home folder.

Limit: there is no liveness check yet (E3-S2), so a printed photo could be enrolled.
"""

import sys

import numpy as np

from face.store import save_embedding

MODEL_NAME = "Facenet512"   # pretrained face recognition network
DETECTOR = "yunet"          # small, fast face finder
CAPTURES = 3                # pictures taken at sign-up

# DeepFace prints emoji, which crashes a Windows console that cannot show them.
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(errors="replace")


class FaceError(Exception):
    """The picture cannot be used. The message is written for the user."""


def get_embedding(frame):
    """Turn one camera picture into an embedding of length 1. The picture is not saved."""
    # Imported here because loading TensorFlow takes several seconds.
    from deepface import DeepFace
    from deepface.modules.exceptions import FaceNotDetected

    try:
        faces = DeepFace.represent(frame, model_name=MODEL_NAME, detector_backend=DETECTOR,
                                   enforce_detection=True)
    except FaceNotDetected:
        raise FaceError("No face found. Look at the camera in good light and try again.")
    if len(faces) > 1:
        raise FaceError("More than one face found. Only you should be in the picture.")

    embedding = np.array(faces[0]["embedding"], dtype=np.float32)
    return embedding / np.linalg.norm(embedding)


def enroll(user_id, frames, embed=get_embedding):
    """Return {"ok": True/False, "message": ...}. Saves only if every picture is usable.

    `embed` is only passed in by tests; the app leaves it out.
    """
    if len(frames) < CAPTURES:
        return {"ok": False, "message": f"{CAPTURES} pictures are needed."}

    embeddings = []
    for number, frame in enumerate(frames, start=1):
        try:
            embeddings.append(embed(frame))
        except FaceError as error:
            return {"ok": False, "message": f"Picture {number}: {error}"}

    average = np.mean(embeddings, axis=0)
    save_embedding(user_id, average / np.linalg.norm(average))
    return {"ok": True, "message": "Face enrolled. The pictures were not saved."}


def capture_from_webcam():
    """Show the camera and take a picture each time the user presses SPACE (Q cancels)."""
    import cv2

    camera = cv2.VideoCapture(0)
    if not camera.isOpened():
        print("No camera found.")
        return []

    frames = []
    while len(frames) < CAPTURES:
        ok, frame = camera.read()
        if not ok:
            print("The camera stopped sending pictures.")
            break
        preview = cv2.flip(frame, 1)   # mirror view; the copy we keep is not mirrored
        text = f"Picture {len(frames) + 1} of {CAPTURES}: SPACE to take, Q to cancel"
        cv2.putText(preview, text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
        cv2.imshow("Face enrollment", preview)

        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            frames = []
            break
        if key == ord(" "):
            frames.append(frame)
            print(f"Took picture {len(frames)}.")

    camera.release()
    cv2.destroyAllWindows()
    return frames


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python -m face.enroll your_name")

    print("The camera will take 3 pictures of your face. Only an encrypted embedding")
    print("(numbers describing your face) is saved. The pictures are not saved.")
    if input("Do you agree? (y/n): ").strip().lower() != "y":
        sys.exit("Cancelled. Nothing was captured.")

    pictures = capture_from_webcam()
    if not pictures:
        sys.exit("Cancelled. Nothing was saved.")
    print("Checking the pictures (the first time can take a while)...")
    print(enroll(sys.argv[1], pictures)["message"])
