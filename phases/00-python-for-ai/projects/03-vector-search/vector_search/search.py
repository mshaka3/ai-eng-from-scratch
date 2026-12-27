"""Find the best matches: top-k, a vector index, k-NN classification. Milestone 3."""

from __future__ import annotations

import numpy as np


def top_k(scores: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray]:
    raise NotImplementedError  # TODO (M3)


def knn_classify(
    train_X: np.ndarray, train_y: np.ndarray, queries: np.ndarray, k: int
) -> np.ndarray:
    raise NotImplementedError  # TODO (M3)


class VectorIndex:
    # TODO (M3): store the ids and vectors you are given.

    def __init__(self, dim: int) -> None:
        raise NotImplementedError

    def __len__(self) -> int:
        raise NotImplementedError

    def add(self, ids: list[str], vectors: np.ndarray) -> None:
        raise NotImplementedError

    def search(self, query: np.ndarray, k: int) -> list[tuple[str, float]]:
        raise NotImplementedError
