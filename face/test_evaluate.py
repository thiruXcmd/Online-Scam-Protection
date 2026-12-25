"""
Tests for the measuring in evaluate.py, with made-up numbers. No photos or models are needed.

    venv\\Scripts\\python -m pytest face/test_evaluate.py
"""

import numpy as np
import pytest

from face.evaluate import choose_threshold, compare_pairs, error_counts, split_people


def test_split_keeps_people_apart_and_is_repeatable():
    people = [f"person{n}" for n in range(11)]
    tuning, test = split_people(people)
    assert set(tuning) & set(test) == set()
    assert set(tuning) | set(test) == set(people)
    assert (len(tuning), len(test)) == (5, 6)
    assert split_people(reversed(people)) == (tuning, test)   # the order given does not matter


def test_every_pair_is_compared_once():
    embeddings = [[1, 0], [0.8, 0.6], [0, 1]]    # two photos of a, one of b
    same, strangers = compare_pairs(embeddings, ["a", "a", "b"])
    assert same == pytest.approx([0.8])
    assert sorted(strangers) == pytest.approx([0, 0.6])


def test_threshold_is_just_above_the_strangers():
    strangers = np.array([0.1, 0.2, 0.3004])
    threshold = choose_threshold(strangers, max_rate=0)
    assert threshold == pytest.approx(0.301)
    assert error_counts(np.array([0.9]), strangers, threshold) == (0, 0)


def test_threshold_allows_the_agreed_share_of_false_accepts():
    strangers = np.arange(1000) / 1000 + 0.0005
    threshold = choose_threshold(strangers, max_rate=0.01)
    assert error_counts(np.array([]), strangers, threshold)[0] == 10


def test_errors_are_counted_on_the_right_side():
    same, strangers = np.array([0.5, 0.39, 0.9]), np.array([0.4, 0.1, 0.0])
    assert error_counts(same, strangers, threshold=0.4) == (1, 1)   # exactly 0.4 is accepted
