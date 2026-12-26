from __future__ import annotations

import numpy as np


def top_k(x: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray]:
    raise NotImplementedError


def padding_mask(lengths: np.ndarray, max_len: int | None = None) -> np.ndarray:
    raise NotImplementedError


def masked_mean(x: np.ndarray, mask: np.ndarray) -> np.ndarray:
    raise NotImplementedError


def gather_rows(table: np.ndarray, ids: np.ndarray) -> np.ndarray:
    raise NotImplementedError


def scatter_add(n: int, ids: np.ndarray, values: np.ndarray) -> np.ndarray:
    raise NotImplementedError
