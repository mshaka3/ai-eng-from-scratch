"""Padded batches of tokens: masks, embedding lookup, pooling. Milestone 4."""

from __future__ import annotations

import numpy as np


def padding_mask(lengths: np.ndarray, max_len: int | None = None) -> np.ndarray:
    raise NotImplementedError  # TODO (M4)


def masked_mean(x: np.ndarray, mask: np.ndarray) -> np.ndarray:
    raise NotImplementedError  # TODO (M4)


def gather_rows(table: np.ndarray, ids: np.ndarray) -> np.ndarray:
    raise NotImplementedError  # TODO (M4)


def scatter_add(n: int, ids: np.ndarray, values: np.ndarray) -> np.ndarray:
    raise NotImplementedError  # TODO (M4)


def sentence_embeddings(
    table: np.ndarray, token_ids: np.ndarray, lengths: np.ndarray
) -> np.ndarray:
    raise NotImplementedError  # TODO (M4)
