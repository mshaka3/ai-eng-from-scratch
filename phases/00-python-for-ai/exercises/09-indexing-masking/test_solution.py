import warnings

import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st
from hypothesis.extra import numpy as hnp

from testkit import assert_no_loops, load_solution

sol = load_solution(__file__)
top_k, padding_mask, masked_mean = sol.top_k, sol.padding_mask, sol.masked_mean
gather_rows, scatter_add = sol.gather_rows, sol.scatter_add

rng = np.random.default_rng(7)


def no_warnings(fn, *args):
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        return fn(*args)


# --- constraints --------------------------------------------------------------------------

CALLS = {
    "top_k": lambda: top_k(np.ones((2, 3)), 2),
    "padding_mask": lambda: padding_mask(np.array([1, 2])),
    "masked_mean": lambda: masked_mean(np.ones((2, 3, 4)), np.ones((2, 3), bool)),
    "gather_rows": lambda: gather_rows(np.ones((3, 2)), np.array([0, 1])),
    "scatter_add": lambda: scatter_add(3, np.array([0, 1]), np.ones(2)),
}


@pytest.mark.parametrize("name", list(CALLS))
def test_no_python_loops(name):
    CALLS[name]()
    assert_no_loops(getattr(sol, name))


def test_inputs_not_modified():
    x = rng.normal(size=(3, 5))
    lengths = np.array([2, 0, 3])
    x3 = rng.normal(size=(3, 4, 2))
    mask = rng.random((3, 4)) > 0.5
    table = rng.normal(size=(6, 2))
    ids = np.array([0, 5, 5, 1])
    vals = rng.normal(size=4)
    copies = [a.copy() for a in (x, lengths, x3, mask, table, ids, vals)]
    top_k(x, 2)
    padding_mask(lengths, 4)
    masked_mean(x3, mask)
    gather_rows(table, ids)
    scatter_add(6, ids, vals)
    for a, c in zip((x, lengths, x3, mask, table, ids, vals), copies, strict=True):
        np.testing.assert_array_equal(a, c)


# --- top_k --------------------------------------------------------------------------------

def test_top_k_example():
    x = np.array([[1.0, 9.0, 3.0, 7.0], [4.0, 2.0, 8.0, 6.0]])
    values, indices = top_k(x, 2)
    np.testing.assert_array_equal(values, [[9, 7], [8, 6]])
    np.testing.assert_array_equal(indices, [[1, 3], [2, 3]])
    assert np.issubdtype(indices.dtype, np.integer)


def test_top_k_full_row_descending():
    x = np.array([[3.0, -1.0, 2.0]])
    values, indices = top_k(x, 3)
    np.testing.assert_array_equal(values, [[3, 2, -1]])
    np.testing.assert_array_equal(indices, [[0, 2, 1]])


def test_top_k_ties_smaller_index_first():
    x = np.array([[5.0, 1.0, 5.0, 5.0, 2.0]])
    values, indices = top_k(x, 4)
    np.testing.assert_array_equal(indices, [[0, 2, 3, 4]])
    np.testing.assert_array_equal(values, [[5, 5, 5, 2]])


def test_top_k_all_equal():
    _, indices = top_k(np.zeros((2, 6)), 3)
    np.testing.assert_array_equal(indices, [[0, 1, 2], [0, 1, 2]])


@pytest.mark.parametrize("k", [0, -1, 4])
def test_top_k_invalid_k(k):
    with pytest.raises(ValueError):
        top_k(np.ones((2, 3)), k)


@given(hnp.arrays(np.float64, st.tuples(st.integers(1, 5), st.integers(1, 8)),
                  elements=st.integers(-3, 3).map(float)), st.data())
def test_top_k_property(x, data):
    k = data.draw(st.integers(1, x.shape[1]))
    values, indices = top_k(x, k)
    assert values.shape == indices.shape == (x.shape[0], k)
    for i in range(x.shape[0]):
        expected = sorted(range(x.shape[1]), key=lambda j: (-x[i, j], j))[:k]
        assert indices[i].tolist() == expected
        np.testing.assert_array_equal(values[i], x[i, expected])


# --- padding_mask -------------------------------------------------------------------------

def test_padding_mask_example():
    m = padding_mask(np.array([2, 0, 3]))
    assert m.dtype == np.bool_
    np.testing.assert_array_equal(m, [[1, 1, 0], [0, 0, 0], [1, 1, 1]])


def test_padding_mask_explicit_max_len():
    m = padding_mask(np.array([1, 2]), max_len=4)
    np.testing.assert_array_equal(m, [[1, 0, 0, 0], [1, 1, 0, 0]])


def test_padding_mask_empty_lengths():
    m = padding_mask(np.array([], dtype=int))
    assert m.shape == (0, 0)


def test_padding_mask_all_zero_lengths():
    assert padding_mask(np.array([0, 0])).shape == (2, 0)


@pytest.mark.parametrize("lengths, max_len", [([1, -1], None), ([3, 1], 2), ([0, 5], 4)])
def test_padding_mask_invalid(lengths, max_len):
    with pytest.raises(ValueError):
        padding_mask(np.array(lengths), max_len)


@given(st.lists(st.integers(0, 10), max_size=8), st.integers(0, 5))
def test_padding_mask_property(lengths, extra):
    lengths = np.array(lengths, dtype=int)
    max_len = (int(lengths.max()) if len(lengths) else 0) + extra
    m = padding_mask(lengths, max_len)
    assert m.shape == (len(lengths), max_len)
    np.testing.assert_array_equal(m.sum(axis=1), lengths)
    for i, n in enumerate(lengths):
        assert m[i, :n].all() and not m[i, n:].any()


# --- masked_mean --------------------------------------------------------------------------

def test_masked_mean_example():
    x = np.array([[[1.0, 10.0], [3.0, 30.0], [100.0, 100.0]],
                  [[2.0, 4.0], [999.0, 999.0], [6.0, 8.0]]])
    mask = np.array([[True, True, False], [True, False, True]])
    np.testing.assert_allclose(masked_mean(x, mask), [[2, 20], [4, 6]])


def test_masked_mean_empty_row_zero_no_warning():
    x = np.ones((2, 3, 2)) * 5
    mask = np.array([[False, False, False], [True, False, False]])
    out = no_warnings(masked_mean, x, mask)
    np.testing.assert_array_equal(out, [[0, 0], [5, 5]])


def test_masked_mean_ignores_padding_values():
    x = np.zeros((1, 4, 1))
    x[0, 2:] = 1e12
    mask = np.array([[True, True, False, False]])
    np.testing.assert_allclose(masked_mean(x, mask), [[0.0]])


@given(st.integers(1, 4), st.integers(1, 6), st.integers(1, 3), st.data())
def test_masked_mean_property(b, t, d, data):
    x = data.draw(hnp.arrays(np.float64, (b, t, d), elements=st.integers(-50, 50).map(float)))
    mask = data.draw(hnp.arrays(np.bool_, (b, t)))
    out = no_warnings(masked_mean, x, mask)
    assert out.shape == (b, d)
    for i in range(b):
        expected = x[i][mask[i]].mean(axis=0) if mask[i].any() else np.zeros(d)
        np.testing.assert_allclose(out[i], expected, atol=1e-9)


# --- gather_rows --------------------------------------------------------------------------

def test_gather_rows_1d_ids():
    table = np.arange(12.0).reshape(4, 3)
    np.testing.assert_array_equal(gather_rows(table, np.array([3, 0, 3])),
                                  [[9, 10, 11], [0, 1, 2], [9, 10, 11]])


def test_gather_rows_2d_ids_shape():
    table = rng.normal(size=(10, 4))
    ids = np.array([[1, 2, 3], [9, 0, 0]])
    out = gather_rows(table, ids)
    assert out.shape == (2, 3, 4)
    np.testing.assert_array_equal(out[1, 0], table[9])


def test_gather_rows_empty_ids():
    out = gather_rows(np.ones((3, 2)), np.array([], dtype=int))
    assert out.shape == (0, 2)


@pytest.mark.parametrize("bad", [[-1], [0, 4], [[1, 2], [-3, 0]]])
def test_gather_rows_out_of_range(bad):
    with pytest.raises(IndexError):
        gather_rows(np.ones((4, 2)), np.array(bad))


# --- scatter_add --------------------------------------------------------------------------

def test_scatter_add_duplicates_accumulate():
    np.testing.assert_array_equal(scatter_add(3, np.array([1, 1]), np.array([2.0, 5.0])),
                                  [0, 7, 0])


def test_scatter_add_2d_values():
    out = scatter_add(2, np.array([0, 1, 0]), np.array([[1.0, 2.0], [3.0, 4.0], [10.0, 20.0]]))
    np.testing.assert_array_equal(out, [[11, 22], [3, 4]])


def test_scatter_add_empty():
    np.testing.assert_array_equal(scatter_add(3, np.array([], dtype=int), np.array([])), [0, 0, 0])


def test_scatter_add_float_output_for_int_values():
    out = scatter_add(2, np.array([0, 0]), np.array([1, 2]))
    np.testing.assert_array_equal(out, [3, 0])


@pytest.mark.parametrize("bad", [[-1], [3], [0, 7]])
def test_scatter_add_out_of_range(bad):
    with pytest.raises(IndexError):
        scatter_add(3, np.array(bad), np.ones(len(bad)))


@given(st.integers(1, 6), st.data())
def test_scatter_add_property(n, data):
    k = data.draw(st.integers(0, 15))
    ids = data.draw(hnp.arrays(np.int64, k, elements=st.integers(0, n - 1)))
    vals = data.draw(hnp.arrays(np.float64, k, elements=st.integers(-9, 9).map(float)))
    out = scatter_add(n, ids, vals)
    expected = np.zeros(n)
    for i, v in zip(ids, vals, strict=True):
        expected[i] += v
    np.testing.assert_array_equal(out, expected)
    assert out.sum() == pytest.approx(vals.sum())
