"""
A small menu to show the whole face module on the webcam: enrol, verify, delete.

Run from the project root:
    venv\\Scripts\\python -m face.demo

It only calls the other files. It does not count retries or offer a code or PIN: in the real
app the decision engine does that, using the `reason` that is shown here.
"""

import math

from face.config import LIVENESS_THRESHOLD, MATCH_THRESHOLD
from face.enroll import delete_user, enroll_from_webcam
from face.liveness import CameraError, run_live_session
from face.verify import verify

MENU = """
=== Face module demo ===
1  Enrol my face
2  Verify that it is me
3  Delete my face data
4  Quit"""

# What each reason means, in words for the user.
REASON_TEXT = {
    "ok": "You are live and your face matches.",
    "no_face": "No face was in view. Stay in front of the camera in good light.",
    "multiple_faces": "More than one face was seen. Only you should be in the picture.",
    "not_live": "The picture could not be confirmed as a live face.",
    "challenge_failed": "The action was not done correctly or in time.",
    "no_match": "The face is not the enrolled person.",
    "not_enrolled": "This user has no enrolled face. Enrol first.",
}


def score_text(value, limit):
    """Show a score and the limit it needs. Always rounded down, so 0.9497 never looks like 0.95."""
    if value is None:
        return "not measured"
    return f"{math.floor(value * 1000) / 1000:.3f} (needs {limit:.2f})"


def show_result(result):
    print()
    print("PASSED" if result["passed"] else "NOT PASSED", "-", REASON_TEXT[result["reason"]])
    print(f"  reason     : {result['reason']}")
    print(f"  similarity : {score_text(result['similarity'], MATCH_THRESHOLD)}")
    print(f"  live score : {score_text(result['live_score'], LIVENESS_THRESHOLD)}")


def do_verify(user_id):
    print("The camera will turn on. Look straight at it, then follow the text on the screen.")
    print("No picture is saved.")

    def session():
        """The normal liveness check, but it also prints what exactly happened."""
        live = run_live_session()
        print(f"\nLiveness check: {live.message}")
        return live

    show_result(verify(user_id, session))


def do_delete(user_id):
    if input(f"Delete the face data of {user_id}? (y/n): ").strip().lower() != "y":
        print("Nothing was deleted.")
    else:
        print("Deleted." if delete_user(user_id) else "This user has no face data.")


def main():
    while True:
        print(MENU)
        choice = input("Choose 1-4: ").strip()
        if choice == "4":
            break
        if choice not in ("1", "2", "3"):
            print("Please type 1, 2, 3 or 4.")
            continue
        user_id = input("User id: ").strip()
        try:
            if choice == "1":
                print(enroll_from_webcam(user_id))
            elif choice == "2":
                do_verify(user_id)
            else:
                do_delete(user_id)
        except (CameraError, ValueError) as error:   # no camera, or a user id that is not allowed
            print(error)


if __name__ == "__main__":
    main()
