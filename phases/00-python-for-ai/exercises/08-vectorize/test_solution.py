import tracemalloc
import warnings

import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st
from hypothesis.extra import numpy as hnp

from testkit import assert_no_loops, load_solution

sol = load_solution(__file__)
pairwise_sq_distances = sol.pairwise_sq_distances
cosine_similarity_matrix = sol.cosine_similarity_matrix
knn = sol.knn


def brute_sq(X, Y):
    return np.array([[float(np.sum((x - y) ** 2)) for y in Y] for x in X]).reshape(len(X), len(Y))


def brute_cos(X, Y):
    out = np.zeros((len(X), len(Y)))
    for i, x in enumerate(X):
        for j, y in enumerate(Y):
            nx, ny = np.linalg.norm(x), np.linalg.norm(y)
            out[i, j] = 0.0 if nx == 0 or ny == 0 else np.dot(x, y) / (nx * ny)
    return np.clip(out, -1, 1)


def peak_mb(fn, *args):
    tracemalloc.start()
    try:
        tracemalloc.reset_peak()
        fn(*args)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return peak / 1e6


def no_warnings(fn, *args):
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        return fn(*args)


rng = np.random.default_rng(42)


# --- constraints --------------------------------------------------------------------------

@pytest.mark.parametrize("name", ["pairwise_sq_distances", "cosine_similarity_matrix", "knn"])
def test_no_python_loops(name):
    X = rng.normal(size=(4, 3))
    (knn(X[0], X, 2) if name == "knn" else getattr(sol, name)(X, X))
    assert_no_loops(getattr(sol, name))


@pytest.mark.parametrize("name", ["pairwise_sq_distances", "cosine_similarity_matrix"])
def test_memory_no_nmd_intermediate(name):
    X = rng.normal(size=(400, 512))
    Y = rng.normal(size=(400, 512))
    getattr(sol, name)(X[:3], Y[:3])  # must be implemented
    mb = peak_mb(getattr(sol, name), X, Y)
    assert mb < 40, f"peak extra memory {mb:.0f} MB: an (n, m, d) intermediate was allocated"


def test_inputs_not_modified():
    X, Y = rng.normal(size=(5, 3)), rng.normal(size=(4, 3))
    X0, Y0 = X.copy(), Y.copy()
    pairwise_sq_distances(X, Y)
    cosine_similarity_matrix(X, Y)
    knn(Y[0], X, 2)
    np.testing.assert_array_equal(X, X0)
    np.testing.assert_array_equal(Y, Y0)


# --- pairwise_sq_distances ----------------------------------------------------------------

def test_sq_example():
    X = np.array([[0.0, 0.0], [1.0, 1.0]])
    Y = np.array([[3.0, 4.0], [0.0, 0.0], [1.0, 0.0]])
    np.testing.assert_allclose(pairwise_sq_distances(X, Y), [[25, 0, 1], [13, 2, 1]], atol=1e-12)


def test_sq_shape_rectangular():
    assert pairwise_sq_distances(rng.normal(size=(7, 3)), rng.normal(size=(2, 3))).shape == (7, 2)


def test_sq_self_distance_zero_and_symmetric():
    X = rng.normal(size=(30, 8))
    D = pairwise_sq_distances(X, X)
    np.testing.assert_allclose(np.diag(D), 0, atol=1e-9)
    np.testing.assert_allclose(D, D.T, atol=1e-9)


def test_sq_never_negative_with_large_offsets():
    # Large common offset: the expanded formula suffers cancellation and goes slightly negative.
    X = rng.normal(size=(200, 16)) + 1e4
    D = pairwise_sq_distances(X, X)
    assert (D >= 0).all()


def test_sq_mismatched_dims():
    with pytest.raises(ValueError):
        pairwise_sq_distances(np.ones((3, 4)), np.ones((3, 5)))


def matrix_pairs():
    """(X, Y) with the same number of columns. Values on a 0.1 grid: no overflow/underflow."""
    elems = st.integers(-1000, 1000).map(lambda v: v / 10)
    return st.integers(1, 6).flatmap(lambda d: st.tuples(
        hnp.arrays(np.float64, st.tuples(st.integers(1, 6), st.just(d)), elements=elems),
        hnp.arrays(np.float64, st.tuples(st.integers(1, 6), st.just(d)), elements=elems),
    ))


@given(matrix_pairs())
def test_sq_property_matches_brute_force(XY):
    X, Y = XY
    D = pairwise_sq_distances(X, Y)
    assert D.shape == (len(X), len(Y))
    assert (D >= 0).all()
    np.testing.assert_allclose(D, brute_sq(X, Y), rtol=1e-6, atol=1e-6)


# --- cosine_similarity_matrix -------------------------------------------------------------

def test_cos_example():
    X = np.array([[1.0, 0.0], [1.0, 1.0]])
    Y = np.array([[2.0, 0.0], [0.0, 3.0], [-1.0, 0.0]])
    s = 1 / np.sqrt(2)
    np.testing.assert_allclose(cosine_similarity_matrix(X, Y), [[1, 0, -1], [s, s, -s]], atol=1e-12)


def test_cos_zero_vectors_are_zero_no_warning():
    X = np.array([[0.0, 0.0], [1.0, 0.0]])
    Y = np.array([[0.0, 0.0], [5.0, 0.0]])
    S = no_warnings(cosine_similarity_matrix, X, Y)
    np.testing.assert_allclose(S, [[0, 0], [0, 1]])
    assert np.isfinite(S).all()


def test_cos_scale_invariant():
    X = rng.normal(size=(5, 4))
    Y = rng.normal(size=(6, 4))
    np.testing.assert_allclose(cosine_similarity_matrix(X * 7.5, Y * 0.01),
                               cosine_similarity_matrix(X, Y), atol=1e-12)


def test_cos_within_bounds_for_parallel_vectors():
    base = rng.normal(size=(1, 50))
    X = base * rng.uniform(0.1, 1e6, size=(300, 1))
    S = cosine_similarity_matrix(X, X)
    assert S.max() <= 1.0 and S.min() >= -1.0
    np.testing.assert_allclose(S, 1.0, atol=1e-12)


@given(matrix_pairs())
def test_cos_property_matches_brute_force(XY):
    X, Y = XY
    S = no_warnings(cosine_similarity_matrix, X, Y)
    assert S.shape == (len(X), len(Y))
    assert ((S >= -1) & (S <= 1)).all()
    np.testing.assert_allclose(S, brute_cos(X, Y), atol=1e-6)


# --- knn ----------------------------------------------------------------------------------

def test_knn_example():
    X = np.array([[0.0, 0.0], [10.0, 0.0], [1.0, 0.0], [3.0, 0.0]])
    out = knn(np.array([0.5, 0.0]), X, 3)
    assert out.tolist() == [0, 2, 3]
    assert np.issubdtype(out.dtype, np.integer)
    assert out.shape == (3,)


def test_knn_k_equals_n():
    X = np.array([[5.0], [1.0], [3.0]])
    assert knn(np.array([0.0]), X, 3).tolist() == [1, 2, 0]


def test_knn_ties_smaller_index_first():
    # Points at equal distance from the origin, in shuffled index positions.
    X = np.array([[2.0, 0.0], [0.0, 1.0], [-1.0, 0.0], [0.0, -2.0], [1.0, 0.0], [0.0, 2.0]])
    assert knn(np.zeros(2), X, 6).tolist() == [1, 2, 4, 0, 3, 5]


def test_knn_many_ties_stable():
    X = np.zeros((40, 3))
    X[::3] = 1.0
    out = knn(np.zeros(3), X, 26)
    expected = [i for i in range(40) if i % 3 != 0][:26]
    assert out.tolist() == expected


@pytest.mark.parametrize("k", [0, -1, 5])
def test_knn_invalid_k(k):
    with pytest.raises(ValueError):
        knn(np.zeros(2), np.ones((4, 2)), k)


@given(st.integers(1, 5).flatmap(lambda d: st.tuples(
    hnp.arrays(np.float64, d, elements=st.integers(-5, 5).map(float)),
    hnp.arrays(np.float64, st.tuples(st.integers(1, 15), st.just(d)),
               elements=st.integers(-5, 5).map(float)))), st.data())
def test_knn_property(qX, data):
    q, X = qX
    k = data.draw(st.integers(1, len(X)))
    out = knn(q, X, k)
    dists = ((X - q) ** 2).sum(axis=1)
    expected = sorted(range(len(X)), key=lambda i: (dists[i], i))[:k]
    assert out.tolist() == expected
