"""
Turns a picture of a face into an embedding: 512 numbers that describe the face.
Two pictures of the same person give similar numbers; different people give different ones.

InsightFace does this in two steps:
  1. detection: find the faces and their eyes, nose and mouth corners
  2. recognition: straighten the face and turn it into 512 numbers (ArcFace)

Try it from the project root with one photo, or two photos to compare them:
    venv\\Scripts\\python -m face.embedder photo1.jpg photo2.jpg
The first run downloads the models (a few hundred MB) to .insightface in your home folder.
The photos are only read. Nothing is saved.

Limits: poor light, masks and side views make the numbers less reliable. This file does not
check that the face is a live person; that is the job of face/liveness.py.
"""

import sys
import warnings
from functools import lru_cache

import numpy as np

from face.config import LIVENESS_THRESHOLD, MODEL_PACK

# InsightFace uses an older scikit-image function, which prints a harmless warning. Hide only that.
warnings.filterwarnings("ignore", message="`estimate` is deprecated", category=FutureWarning)


class FaceError(Exception):
    """The picture cannot be used.

    reason: a short code for the program, such as "no_face" or "multiple_faces".
    The message is written for the user.
    """

    def __init__(self, reason, message):
        super().__init__(message)
        self.reason = reason


@lru_cache(maxsize=1)   # remembers the result, so the slow loading happens only once
def load_model():
    # Imported here because it is slow and not every test needs it.
    from insightface.app import FaceAnalysis

    # The pack can also guess age and gender. We do not need that, so it is not loaded.
    # The liveness add-on gives every face a `liveness` result. "observe" means it only reports;
    # face/liveness.py and face/enroll.py decide what to do with a face that is not live.
    model = FaceAnalysis(name=MODEL_PACK, allowed_modules=["detection", "recognition"],
                         addons=["liveness"], liveness_mode="observe",
                         liveness_threshold=LIVENESS_THRESHOLD,
                         providers=["CPUExecutionProvider"])
    model.prepare(ctx_id=-1)   # -1 = use the processor, no graphics card needed
    return model


def find_one_face(image, model=None):
    """Return the only face in the picture (BGR, as OpenCV gives it), or raise FaceError.

    `model` is only passed in by tests; the app leaves it out.
    """
    faces = (model or load_model()).get(image)
    if len(faces) == 0:
        raise FaceError("no_face", "No face found. Look at the camera in good light.")
    if len(faces) > 1:
        raise FaceError("multiple_faces", "More than one face found. Only you should be in the picture.")
    return faces[0]


def normalise(embedding):
    """Scale the list of numbers to length 1, so only its direction matters."""
    embedding = np.asarray(embedding, dtype=np.float32)
    return embedding / np.linalg.norm(embedding)


def get_embedding(image, model=None):
    """Turn a picture with exactly one face into a normalised embedding."""
    return normalise(find_one_face(image, model).embedding)


if __name__ == "__main__":
    import cv2

    if len(sys.argv) not in (2, 3):
        sys.exit("Usage: python -m face.embedder photo1.jpg [photo2.jpg]")

    embeddings = []
    for path in sys.argv[1:]:
        picture = cv2.imread(path)
        if picture is None:
            sys.exit(f"Cannot open {path} as a picture.")
        try:
            embeddings.append(get_embedding(picture))
        except FaceError as error:
            sys.exit(f"{path}: {error.reason} - {error}")
        print(f"{path}: {len(embeddings[-1])} numbers, length {np.linalg.norm(embeddings[-1]):.3f}")

    if len(embeddings) == 2:
        # For lists of length 1, multiplying and adding up gives the cosine similarity.
        print(f"Similarity: {embeddings[0] @ embeddings[1]:.3f} (1 = same direction, near 0 = unrelated)")
