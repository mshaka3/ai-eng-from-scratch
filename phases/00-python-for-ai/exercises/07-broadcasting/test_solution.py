import warnings

import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st
from hypothesis.extra import numpy as hnp

from testkit import assert_no_loops, load_solution

sol = load_solution(__file__)


# --- Part A -------------------------------------------------------------------------------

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
    predicted = getattr(sol, name)
    assert predicted is not Ellipsis, f"{name} is not answered yet"
    assert predicted is None or (
        isinstance(predicted, tuple) and all(isinstance(d, int) for d in predicted)
    ), f"{name} must be a tuple of ints or None, got {predicted!r}"
    assert predicted == actual_shape(EXPRESSIONS[name]), f"{name}: wrong prediction"


# --- Part B: constraints ------------------------------------------------------------------

PART_B = ["center_columns", "normalize_rows", "outer_sum", "standardize"]


@pytest.mark.parametrize("name", PART_B)
def test_no_python_loops(name):
    fn = getattr(sol, name)
    # the function must be implemented before the loop check means anything
    args = {"outer_sum": (np.ones(2), np.ones(3))}.get(name, (np.ones((2, 3)),))
    fn(*args)
    assert_no_loops(fn)


@pytest.mark.parametrize("name", PART_B)
def test_inputs_not_modified(name):
    rng = np.random.default_rng(0)
    if name == "outer_sum":
        a, b = rng.normal(size=4), rng.normal(size=3)
        a0, b0 = a.copy(), b.copy()
        sol.outer_sum(a, b)
        np.testing.assert_array_equal(a, a0)
        np.testing.assert_array_equal(b, b0)
    else:
        x = rng.normal(size=(5, 3))
        x0 = x.copy()
        getattr(sol, name)(x)
        np.testing.assert_array_equal(x, x0)


# --- center_columns -----------------------------------------------------------------------

def test_center_columns_example():
    x = np.array([[1.0, 10.0], [3.0, 20.0], [5.0, 60.0]])
    expected = np.array([[-2.0, -20.0], [0.0, -10.0], [2.0, 30.0]])
    np.testing.assert_allclose(sol.center_columns(x), expected)


def test_center_columns_single_row_is_zero():
    np.testing.assert_allclose(sol.center_columns(np.array([[4.0, -2.0, 7.0]])), np.zeros((1, 3)))


def test_center_columns_rectangular_not_rows():
    x = np.arange(12.0).reshape(4, 3)
    out = sol.center_columns(x)
    assert out.shape == (4, 3)
    np.testing.assert_allclose(out.mean(axis=0), 0, atol=1e-12)


matrices = hnp.arrays(np.float64, hnp.array_shapes(min_dims=2, max_dims=2, max_side=8),
                      elements=st.floats(-1e3, 1e3))


@given(matrices)
def test_center_columns_property(x):
    out = sol.center_columns(x)
    assert out.shape == x.shape
    np.testing.assert_allclose(out.mean(axis=0), 0, atol=1e-9)
    np.testing.assert_allclose(out - out[0], x - x[0], atol=1e-9)  # only shifts each column


# --- normalize_rows -----------------------------------------------------------------------

def test_normalize_rows_example():
    x = np.array([[3.0, 4.0], [0.0, 2.0]])
    np.testing.assert_allclose(sol.normalize_rows(x), [[0.6, 0.8], [0.0, 1.0]])


def test_normalize_rows_zero_row_stays_zero_no_nan():
    x = np.array([[0.0, 0.0, 0.0], [1.0, 2.0, 2.0]])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        out = sol.normalize_rows(x)
    np.testing.assert_allclose(out, [[0, 0, 0], [1 / 3, 2 / 3, 2 / 3]])


def test_normalize_rows_tiny_row_divided_by_eps():
    x = np.array([[1e-13, 0.0]])
    np.testing.assert_allclose(sol.normalize_rows(x, eps=1e-12), [[0.1, 0.0]])


def test_normalize_rows_custom_eps():
    x = np.array([[0.5, 0.0]])
    np.testing.assert_allclose(sol.normalize_rows(x, eps=2.0), [[0.25, 0.0]])


@given(matrices)
def test_normalize_rows_property(x):
    out = sol.normalize_rows(x)
    assert out.shape == x.shape
    assert np.isfinite(out).all()
    norms = np.linalg.norm(x, axis=1)
    big = norms > 1e-6
    np.testing.assert_allclose(np.linalg.norm(out[big], axis=1), 1.0, rtol=1e-9)
    # direction preserved: out is a non-negative multiple of x
    np.testing.assert_allclose(out[big] * norms[big, None], x[big], rtol=1e-7, atol=1e-9)


# --- outer_sum ----------------------------------------------------------------------------

def test_outer_sum_example():
    out = sol.outer_sum(np.array([0.0, 10.0]), np.array([1.0, 2.0, 3.0]))
    np.testing.assert_array_equal(out, [[1, 2, 3], [11, 12, 13]])


def test_outer_sum_shapes():
    assert sol.outer_sum(np.ones(5), np.ones(1)).shape == (5, 1)
    assert sol.outer_sum(np.ones(1), np.ones(4)).shape == (1, 4)


@given(hnp.arrays(np.float64, st.integers(1, 10), elements=st.floats(-1e6, 1e6)),
       hnp.arrays(np.float64, st.integers(1, 10), elements=st.floats(-1e6, 1e6)))
def test_outer_sum_property(a, b):
    out = sol.outer_sum(a, b)
    assert out.shape == (len(a), len(b))
    for i in range(len(a)):
        for j in range(len(b)):
            assert out[i, j] == a[i] + b[j]


# --- standardize --------------------------------------------------------------------------

def reference_standardize(x, axis):
    mean = x.mean(axis=axis, keepdims=True)
    std = x.std(axis=axis, keepdims=True)
    out = np.zeros_like(x)
    np.divide(x - mean, std, out=out, where=std != 0)
    return out


def test_standardize_example_axis0():
    x = np.array([[1.0, 5.0], [3.0, 5.0]])
    np.testing.assert_allclose(sol.standardize(x), [[-1.0, 0.0], [1.0, 0.0]])


def test_standardize_axis1():
    x = np.array([[1.0, 3.0], [2.0, 2.0]])
    np.testing.assert_allclose(sol.standardize(x, axis=1), [[-1.0, 1.0], [0.0, 0.0]])


def test_standardize_negative_axis_3d():
    rng = np.random.default_rng(1)
    x = rng.normal(size=(2, 3, 4))
    np.testing.assert_allclose(sol.standardize(x, axis=-1), reference_standardize(x, -1))
    np.testing.assert_allclose(sol.standardize(x, axis=1), reference_standardize(x, 1))


def test_standardize_constant_no_warning():
    x = np.full((4, 3), 7.0)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        out = sol.standardize(x)
    np.testing.assert_array_equal(out, np.zeros((4, 3)))


def test_standardize_uses_population_std():
    x = np.array([[0.0], [2.0]])
    np.testing.assert_allclose(sol.standardize(x), [[-1.0], [1.0]])


# integer-valued floats keep "constant along the axis" exact, so std == 0 really is 0
@given(hnp.arrays(np.float64, hnp.array_shapes(min_dims=1, max_dims=3, max_side=6),
                  elements=st.integers(-1000, 1000).map(float)), st.data())
def test_standardize_property(x, data):
    axis = data.draw(st.integers(-x.ndim, x.ndim - 1))
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        out = sol.standardize(x, axis=axis)
    assert out.shape == x.shape
    np.testing.assert_allclose(out, reference_standardize(x, axis), atol=1e-7)
