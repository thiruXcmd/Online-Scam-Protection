"""
Tests for the embedder. No camera is needed. The real-model tests use a sample group photo
that comes with InsightFace, and download the models the first time.

    venv\\Scripts\\python -m pytest face/test_embedder.py
"""

from types import SimpleNamespace

import numpy as np
import pytest

from face.embedder import FaceError, get_embedding, load_model


class FakeModel:
    """Stands in for InsightFace and "finds" the faces it was given."""

    def __init__(self, *embeddings):
        self.faces = [SimpleNamespace(embedding=np.array(e)) for e in embeddings]

    def get(self, image):
        return self.faces


def test_embedding_is_scaled_to_length_one():
    assert np.allclose(get_embedding("picture", FakeModel([3.0, 4.0])), [0.6, 0.8])


def test_no_face_and_two_faces_give_clear_errors():
    with pytest.raises(FaceError, match="No face found") as error:
        get_embedding("picture", FakeModel())
    assert error.value.reason == "no_face"

    with pytest.raises(FaceError, match="More than one face") as error:
        get_embedding("picture", FakeModel([1.0], [1.0]))
    assert error.value.reason == "multiple_faces"


def test_real_model():
    from insightface.data import get_image

    group = get_image("t1")
    with pytest.raises(FaceError) as error:
        get_embedding(group)
    assert error.value.reason == "multiple_faces"

    with pytest.raises(FaceError) as error:
        get_embedding(np.full((480, 640, 3), 128, dtype=np.uint8))   # a plain grey picture
    assert error.value.reason == "no_face"

    # Cut one person out of the group photo, with some space around the face.
    x1, y1, x2, y2 = load_model().get(group)[0].bbox.astype(int)
    space = (x2 - x1) // 3
    person = group[max(y1 - space, 0):y2 + space, max(x1 - space, 0):x2 + space]
    embedding = get_embedding(person)
    assert embedding.shape == (512,)
    assert np.linalg.norm(embedding) == pytest.approx(1.0, abs=1e-5)
    # The same person in a slightly darker picture must still give nearly the same numbers.
    assert embedding @ get_embedding((person * 0.8).astype(np.uint8)) > 0.9


def test_model_is_loaded_only_once():
    assert load_model() is load_model()
