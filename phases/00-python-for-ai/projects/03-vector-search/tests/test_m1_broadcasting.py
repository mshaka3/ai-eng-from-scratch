import math
import warnings
from collections import Counter

import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st
from hypothesis.extra import numpy as hnp

from testkit import assert_no_loops
from vector_search import embed, predictions
from vector_search.embed import bag_of_words, build_vocab, normalize_rows, tfidf, tokenize

# --- Part A: shape predictions ------------------------------------------------------------


def o(*shape):
    return np.ones(shape)


EXPRESSIONS = {
    "Q1": lambda: o(3, 1) + o(4),
    "Q2": lambda: o(5, 4) + o(4),
    "Q3": lambda: o(5, 4) + o(5),
    "Q4": lambda: o(2, 1, 3) * o(4, 1),
    "Q5": lambda: o(8, 1, 6, 1) + o(7, 1, 5),
    "Q6": lambda: o(3) + o(3, 1),
    "Q7": lambda: o(3) @ o(3),
    "Q8": lambda: o(2, 3, 4) @ o(4, 5),
    "Q9": lambda: o(4, 3) @ o(4, 3),
    "Q10": lambda: o(32, 10, 64) @ o(32, 64, 10),
    "Q11": lambda: o(2, 3, 4).sum(axis=0),
    "Q12": lambda: o(2, 3, 4).mean(axis=-1, keepdims=True),
    "Q13": lambda: o(3, 4)[:, None, :],
    "Q14": lambda: o(3, 4)[None] + o(5, 1, 4),
    "Q15": lambda: o(2, 3, 4).transpose(2, 0, 1),
    "Q16": lambda: o(6).reshape(2, -1),
}


def actual_shape(expr):
    try:
        return np.shape(expr())
    except ValueError:
        return None


@pytest.mark.parametrize("name", list(EXPRESSIONS))
def test_predictions(name):
    predicted = getattr(predictions, name)
    assert predicted is not Ellipsis, f"{name} is not answered yet"
    assert predicted is None or (
        isinstance(predicted, tuple) and all(isinstance(d, int) for d in predicted)
    ), f"{name} must be a tuple of ints or None, got {predicted!r}"
    assert predicted == actual_shape(EXPRESSIONS[name]), f"{name}: wrong prediction"


# --- build_vocab --------------------------------------------------------------------------


def test_tokenize_is_given():
    assert tokenize("The cat, the HAT! 42") == ["the", "cat", "the", "hat", "42"]


def test_build_vocab_example():
    assert build_vocab(["the cat sat", "The dog"]) == {"cat": 0, "dog": 1, "sat": 2, "the": 3}


def test_build_vocab_empty():
    assert build_vocab([]) == {}
    assert build_vocab(["", "!!"]) == {}


words = st.sampled_from(["apple", "bank", "river", "money", "Fish", "loan", "x1"])
docs_strategy = st.lists(st.lists(words, max_size=8).map(" ".join), max_size=6)


@given(docs_strategy)
def test_build_vocab_property(docs):
    vocab = build_vocab(docs)
    tokens = sorted({t for d in docs for t in tokenize(d)})
    assert list(vocab) == tokens, "keys must be every distinct token, in sorted order"
    assert list(vocab.values()) == list(range(len(tokens)))


# --- bag_of_words -------------------------------------------------------------------------


def test_bag_of_words_example():
    vocab = {"cat": 0, "dog": 1, "the": 2}
    out = bag_of_words(["the cat and the dog", "dog dog", "a fish"], vocab)
    np.testing.assert_array_equal(out, [[1, 1, 2], [0, 2, 0], [0, 0, 0]])
    assert out.dtype == np.float64


def test_bag_of_words_shapes():
    vocab = {"a": 0, "b": 1}
    assert bag_of_words([], vocab).shape == (0, 2)
    assert bag_of_words(["a"], {}).shape == (1, 0)


@given(docs_strategy, st.data())
def test_bag_of_words_property(docs, data):
    all_tokens = sorted({t for d in docs for t in tokenize(d)})
    kept = data.draw(st.lists(st.sampled_from(all_tokens), unique=True) if all_tokens
                     else st.just([]))
    vocab = {t: i for i, t in enumerate(kept)}
    out = bag_of_words(docs, vocab)
    assert out.shape == (len(docs), len(vocab))
    for i, d in enumerate(docs):
        counts = Counter(tokenize(d))
        for t, j in vocab.items():
            assert out[i, j] == counts[t]


# --- tfidf --------------------------------------------------------------------------------


def brute_tfidf(counts):
    n, v = counts.shape
    out = np.zeros((n, v))
    for j in range(v):
        df = sum(1 for i in range(n) if counts[i, j] > 0)
        idf = math.log((1 + n) / (1 + df)) + 1
        for i in range(n):
            total = counts[i].sum()
            out[i, j] = 0.0 if total == 0 else counts[i, j] / total * idf
    return out


def test_tfidf_example():
    counts = np.array([[2.0, 0.0], [1.0, 1.0]])
    idf_rare = math.log(3 / 2) + 1
    np.testing.assert_allclose(tfidf(counts), [[1.0, 0.0], [0.5, 0.5 * idf_rare]])


def test_tfidf_rare_word_outweighs_common_word():
    counts = np.array([[1.0, 1.0], [1.0, 0.0], [1.0, 0.0]])
    out = tfidf(counts)
    assert out[0, 1] > out[0, 0]


def test_tfidf_empty_document_is_zero_without_warnings():
    counts = np.array([[0.0, 0.0, 0.0], [1.0, 3.0, 0.0]])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        out = tfidf(counts)
    np.testing.assert_array_equal(out[0], [0, 0, 0])
    assert np.isfinite(out).all()


def test_tfidf_no_documents():
    assert tfidf(np.zeros((0, 3))).shape == (0, 3)


@given(hnp.arrays(np.float64, hnp.array_shapes(min_dims=2, max_dims=2, max_side=7),
                  elements=st.integers(0, 5).map(float)))
def test_tfidf_property(counts):
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        out = tfidf(counts)
    assert out.shape == counts.shape
    np.testing.assert_allclose(out, brute_tfidf(counts), rtol=1e-12, atol=1e-12)


# --- normalize_rows -----------------------------------------------------------------------


def test_normalize_rows_example():
    x = np.array([[3.0, 4.0], [0.0, 2.0]])
    np.testing.assert_allclose(normalize_rows(x), [[0.6, 0.8], [0.0, 1.0]])


def test_normalize_rows_zero_row_stays_zero_no_nan():
    x = np.array([[0.0, 0.0, 0.0], [1.0, 2.0, 2.0]])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        out = normalize_rows(x)
    np.testing.assert_allclose(out, [[0, 0, 0], [1 / 3, 2 / 3, 2 / 3]])


def test_normalize_rows_tiny_row_divided_by_eps():
    np.testing.assert_allclose(normalize_rows(np.array([[1e-13, 0.0]]), eps=1e-12), [[0.1, 0.0]])


def test_normalize_rows_custom_eps():
    np.testing.assert_allclose(normalize_rows(np.array([[0.5, 0.0]]), eps=2.0), [[0.25, 0.0]])


def test_normalize_rows_not_square():
    x = np.arange(1.0, 7.0).reshape(3, 2)
    np.testing.assert_allclose(np.linalg.norm(normalize_rows(x), axis=1), 1.0)
    x = np.arange(1.0, 7.0).reshape(2, 3)
    np.testing.assert_allclose(np.linalg.norm(normalize_rows(x), axis=1), 1.0)


matrices = hnp.arrays(np.float64, hnp.array_shapes(min_dims=2, max_dims=2, max_side=8),
                      elements=st.floats(-1e3, 1e3))


@given(matrices)
def test_normalize_rows_property(x):
    out = normalize_rows(x)
    assert out.shape == x.shape
    assert np.isfinite(out).all()
    norms = np.linalg.norm(x, axis=1)
    big = norms > 1e-6
    np.testing.assert_allclose(np.linalg.norm(out[big], axis=1), 1.0, rtol=1e-9)
    # direction preserved: out is a non-negative multiple of x
    np.testing.assert_allclose(out[big] * norms[big, None], x[big], rtol=1e-7, atol=1e-9)


# --- constraints --------------------------------------------------------------------------


@pytest.mark.parametrize("name", ["tfidf", "normalize_rows"])
def test_no_python_loops(name):
    fn = getattr(embed, name)
    fn(np.ones((2, 3)))  # must be implemented before the loop check means anything
    assert_no_loops(fn)


def test_inputs_not_modified():
    rng = np.random.default_rng(0)
    counts = rng.integers(0, 4, size=(5, 3)).astype(float)
    x = rng.normal(size=(5, 3))
    counts0, x0 = counts.copy(), x.copy()
    tfidf(counts)
    normalize_rows(x)
    np.testing.assert_array_equal(counts, counts0)
    np.testing.assert_array_equal(x, x0)
