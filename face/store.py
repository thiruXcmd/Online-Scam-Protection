"""
Save, load and delete face embeddings, always encrypted.

An embedding is a list of 512 numbers that describes a face. It is still biometric data:
it cannot be changed like a password, so it is never written to disk as plain numbers.

One file per user: data/face_embeddings/<user_id>.bin (data/ is not in Git).
Inside the encrypted file we also keep:
  - the model name, because embeddings from different models cannot be compared
  - the user id, so that renaming one user's file to another's name does not work

The key is kept OUTSIDE the project, in the home folder, so that copying or uploading the
project folder does not take the key with it. It does NOT protect against someone who can
use this computer account. A real system would keep the key in a key management service.
"""

import json
import re
from pathlib import Path

import numpy as np
from cryptography.fernet import Fernet

from face.config import MODEL_PACK

FACES_DIR = Path("data/face_embeddings")
KEY_FILE = Path.home() / ".fraud_demo_face.key"


def _cipher():
    """The encryption tool (Fernet = AES plus a tamper check). Makes the key on first use."""
    if not KEY_FILE.exists():
        KEY_FILE.write_bytes(Fernet.generate_key())
    return Fernet(KEY_FILE.read_bytes())


def _path(user_id):
    # Only simple names, so a user id such as "../x" cannot write somewhere else.
    if not re.fullmatch(r"[A-Za-z0-9_-]+", user_id):
        raise ValueError("user id may only contain letters, numbers, _ and -")
    # Small letters, because Windows treats Asha.bin and asha.bin as the same file.
    return FACES_DIR / f"{user_id.lower()}.bin"


def save_embedding(user_id, embedding):
    path = _path(user_id)
    record = {"user": user_id.lower(), "model": MODEL_PACK,
              "embedding": np.asarray(embedding, dtype=float).tolist()}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(_cipher().encrypt(json.dumps(record).encode()))


def load_embedding(user_id):
    """Return the user's embedding, or None if they have not enrolled with this model."""
    path = _path(user_id)
    if not path.exists():
        return None
    record = json.loads(_cipher().decrypt(path.read_bytes()))
    if record["model"] != MODEL_PACK or record["user"] != user_id.lower():
        return None
    return np.array(record["embedding"], dtype=np.float32)


def delete_embedding(user_id):
    """Delete the user's file. Returns False if there was none."""
    path = _path(user_id)
    if not path.exists():
        return False
    path.unlink()
    return True
