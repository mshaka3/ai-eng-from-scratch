from __future__ import annotations

import numpy as np


def pairwise_sq_distances(X: np.ndarray, Y: np.ndarray) -> np.ndarray:
    raise NotImplementedError


def cosine_similarity_matrix(X: np.ndarray, Y: np.ndarray) -> np.ndarray:
    raise NotImplementedError


def knn(query: np.ndarray, X: np.ndarray, k: int) -> np.ndarray:
    raise NotImplementedError
