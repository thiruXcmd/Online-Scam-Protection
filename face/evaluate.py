"""
Measures how well the face matching works, and compares two pretrained models:
  - ArcFace from InsightFace (the one this project uses)
  - Facenet512 through DeepFace

Run from the project root (takes a few minutes):
    venv\\Scripts\\python -m face.evaluate                 uses data/faces/<person>/
    venv\\Scripts\\python -m face.evaluate data/my_photos  uses another folder

How it works:
  1. The PEOPLE (not the photos) are split at random into a tuning group and a test group,
     so nobody is in both.
  2. Every photo is compared with every other photo of its group. Two photos of one person
     should match; photos of two people should not.
  3. The threshold is chosen on the tuning group only.
  4. The errors are counted on the test group, which had no part in choosing the threshold:
       false accept rate = share of stranger pairs that are wrongly accepted
       false reject rate = share of same-person pairs that are wrongly rejected
Nothing is trained and no embedding is saved. Each model gets its own threshold, because
their similarity scores are on different scales.

To compare only the recognition, both models get the face found by the same detector
(InsightFace's). DeepFace's own small detector, yunet, missed many of these faces. DeepFace's
"Facenet2018" setting is used because it rejected fewer real pairs than the default one. Both
choices were made on the tuning group.

Limits: a small group gives rough numbers, and the pairs share photos, so they are not
independent. This tests matching only, not liveness. The app compares a webcam picture with
the average of 5 pictures, which is not the same as comparing two single photos.
"""

import os
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from face.config import MATCH_THRESHOLD, MAX_FALSE_ACCEPT_RATE, SPLIT_SEED
from face.embedder import FaceError, find_one_face, get_embedding, normalise

PHOTO_TYPES = (".jpg", ".jpeg", ".png")


# --- Turning photos into embeddings ---

def cut_out_face(image, face):
    """Cut out the face, turned so that the eyes are level. `face` comes from InsightFace."""
    import cv2

    x1, y1, x2, y2 = (float(value) for value in face.bbox)
    eye_a, eye_b = face.kps[0], face.kps[1]
    tilt = float(np.degrees(np.arctan2(eye_b[1] - eye_a[1], eye_b[0] - eye_a[0])))
    centre, width, height = ((x1 + x2) / 2, (y1 + y2) / 2), int(x2 - x1), int(y2 - y1)
    move = cv2.getRotationMatrix2D(centre, tilt, 1.0)
    move[:, 2] += [width / 2 - centre[0], height / 2 - centre[1]]   # put the face in the middle
    return cv2.warpAffine(image, move, (width, height))


def facenet_embedding(image):
    """The same job as get_embedding(), but with Facenet512 through DeepFace."""
    os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
    # Imported here because loading TensorFlow takes several seconds.
    from deepface import DeepFace

    face = cut_out_face(image, find_one_face(image))
    # "skip" = do not look for a face again; this picture already is the face.
    answer = DeepFace.represent(face, model_name="Facenet512", detector_backend="skip",
                                normalization="Facenet2018")
    return normalise(answer[0]["embedding"])


MODELS = {"ArcFace (InsightFace)": get_embedding, "Facenet512 (DeepFace)": facenet_embedding}


def embed_all(model_name, paths):
    """Returns {path: embedding}, or {path: reason} for a photo that cannot be used."""
    import cv2

    # DeepFace prints emoji, which crashes a Windows console that cannot show them.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    answers = {}
    for path in paths:
        picture = cv2.imread(str(path))
        try:
            answers[path] = "unreadable" if picture is None else MODELS[model_name](picture)
        except FaceError as error:
            answers[path] = error.reason
    return answers


# --- The measuring. Plain functions, tested in test_evaluate.py without any photos. ---

def split_people(people, seed=SPLIT_SEED):
    """Split the people at random into two halves: (tuning, test)."""
    people = sorted(people)
    random.Random(seed).shuffle(people)
    middle = len(people) // 2
    return people[:middle], people[middle:]


def compare_pairs(embeddings, people):
    """Compare every photo with every other one.

    embeddings[i] is a photo of people[i]. Returns the similarities of the same-person pairs
    and of the stranger pairs.
    """
    embeddings, people = np.array(embeddings), np.array(people)
    similarity = embeddings @ embeddings.T      # all pairs at once (the lengths are 1)
    first, second = np.triu_indices(len(people), k=1)   # each pair once, no photo with itself
    same = people[first] == people[second]
    values = similarity[first, second]
    return values[same], values[~same]


def choose_threshold(strangers, max_rate=MAX_FALSE_ACCEPT_RATE):
    """The lowest threshold (3 decimals) that accepts at most max_rate of the stranger pairs."""
    highest_first = np.sort(strangers)[::-1]
    allowed = int(max_rate * len(strangers))    # this many stranger pairs may be accepted
    return float((np.floor(highest_first[allowed] * 1000) + 1) / 1000)   # just above the next one


def error_counts(same, strangers, threshold):
    """Returns (false accepts, false rejects)."""
    return int(np.sum(strangers >= threshold)), int(np.sum(same < threshold))


# --- The report ---

def group_pairs(embeddings, group):
    """Pick this group's photos and compare them. The person is the name of the folder."""
    paths = [path for path in embeddings if path.parent.name in group]
    return compare_pairs([embeddings[path] for path in paths], [path.parent.name for path in paths])


def rate(count, total):
    return f"{count / total:.2%} ({count}/{total})"


def main(folder):
    paths = sorted(path for path in Path(folder).glob("*/*") if path.suffix.lower() in PHOTO_TYPES)
    people = {path.parent.name for path in paths}
    if len(people) < 4:
        sys.exit(f"{folder} needs photos of at least 4 people, in one folder per person.")
    print(f"{len(paths)} photos of {len(people)} people in {folder}. Please wait...")

    # The two models work at the same time, each in its own process.
    with ProcessPoolExecutor(max_workers=2) as pool:
        jobs = {name: pool.submit(embed_all, name, paths) for name in MODELS}
        answers = {name: job.result() for name, job in jobs.items()}

    # Only use photos that both models accept, so both are tested on exactly the same pairs.
    usable = [path for path in paths
              if all(isinstance(answers[name][path], np.ndarray) for name in MODELS)]
    print(f"\nUsed {len(usable)} photos. Left out {len(paths) - len(usable)}, because a model found "
          "no face or more than one:")
    for name in MODELS:
        reasons = [answer for answer in answers[name].values() if isinstance(answer, str)]
        print(f"  {name}: " + (", ".join(f"{reasons.count(r)} {r}" for r in sorted(set(reasons))) or "none"))

    tuning, test = split_people(people)
    print(f"People: {len(tuning)} for tuning, {len(test)} for testing (nobody in both).")
    print(f"Threshold rule: at most {MAX_FALSE_ACCEPT_RATE:.1%} false accepts in the tuning group.\n")

    print(f"{'TEST GROUP':<25}{'Threshold':<11}{'False accept rate':<22}False reject rate")
    rows = [(name, None) for name in MODELS]
    rows.append(("ArcFace, limit in config", MATCH_THRESHOLD))
    for label, threshold in rows:
        name = label if label in MODELS else "ArcFace (InsightFace)"
        embeddings = {path: answers[name][path] for path in usable}
        if threshold is None:
            threshold = choose_threshold(group_pairs(embeddings, tuning)[1])
        same, strangers = group_pairs(embeddings, test)
        accepts, rejects = error_counts(same, strangers, threshold)
        print(f"{label:<25}{threshold:<11.3f}{rate(accepts, len(strangers)):<22}{rate(rejects, len(same))}")

    print("\nThe numbers are rough: few people, and pairs that share photos.")
    print("To use a measured threshold, change MATCH_THRESHOLD in face/config.py by hand.")


if __name__ == "__main__":
    if len(sys.argv) > 2:
        sys.exit("Usage: python -m face.evaluate [folder]")
    main(sys.argv[1] if len(sys.argv) == 2 else "data/faces")
