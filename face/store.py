"""
E3-S1: Save and load face embeddings, always encrypted.

An embedding is a list of 512 numbers that describes a face. It is still biometric data:
it cannot be changed like a password, so it is never written to disk as plain numbers.

One file per user: data/faces/<user_id>.bin (data/ is not in Git).

The key is kept OUTSIDE the project, in the home folder, so that copying or uploading the
project folder does not take the key with it. It does NOT protect against someone who can
use this computer account. A real system would keep the key in a key management service.
"""

import os
import re
from pathlib import Path

import numpy as np
from cryptography.fernet import Fernet

FACES_DIR = Path("data/faces")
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
    return FACES_DIR / f"{user_id}.bin"


def save_embedding(user_id, embedding):
    path = _path(user_id)
    os.makedirs(path.parent, exist_ok=True)
    plain = np.asarray(embedding, dtype=np.float32).tobytes()
    path.write_bytes(_cipher().encrypt(plain))


def load_embedding(user_id):
    """Return the user's embedding, or None if they have not enrolled."""
    path = _path(user_id)
    if not path.exists():
        return None
    return np.frombuffer(_cipher().decrypt(path.read_bytes()), dtype=np.float32)
