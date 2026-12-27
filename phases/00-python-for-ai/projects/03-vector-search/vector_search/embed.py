"""Turn text into vectors. Milestone 1."""

from __future__ import annotations

import re

import numpy as np


def tokenize(text: str) -> list[str]:
    """Given, not a TODO: lowercase `text` and split it into runs of letters and digits."""
    return re.findall(r"[a-z0-9]+", text.lower())


def build_vocab(docs: list[str]) -> dict[str, int]:
    raise NotImplementedError  # TODO (M1)


def bag_of_words(docs: list[str], vocab: dict[str, int]) -> np.ndarray:
    raise NotImplementedError  # TODO (M1)


def tfidf(counts: np.ndarray) -> np.ndarray:
    raise NotImplementedError  # TODO (M1)


def normalize_rows(x: np.ndarray, eps: float = 1e-12) -> np.ndarray:
    raise NotImplementedError  # TODO (M1)
