import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st
from hypothesis.extra import numpy as hnp

from testkit import assert_no_loops
from vector_search import search
from vector_search.embed import bag_of_words, build_vocab, tfidf
from vector_search.search import VectorIndex, knn_classify, top_k

rng = np.random.default_rng(7)


# --- top_k --------------------------------------------------------------------------------


def test_top_k_example():
    x = np.array([[1.0, 9.0, 3.0, 7.0], [4.0, 2.0, 8.0, 6.0]])
    values, indices = top_k(x, 2)
    np.testing.assert_array_equal(values, [[9, 7], [8, 6]])
    np.testing.assert_array_equal(indices, [[1, 3], [2, 3]])
    assert np.issubdtype(indices.dtype, np.integer)


def test_top_k_full_row_descending():
    values, indices = top_k(np.array([[3.0, -1.0, 2.0]]), 3)
    np.testing.assert_array_equal(values, [[3, 2, -1]])
    np.testing.assert_array_equal(indices, [[0, 2, 1]])


def test_top_k_ties_smaller_index_first():
    values, indices = top_k(np.array([[5.0, 1.0, 5.0, 5.0, 2.0]]), 4)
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


# --- knn_classify -------------------------------------------------------------------------


def test_knn_classify_example():
    train_X = np.array([[0.0, 0.0], [0.0, 1.0], [10.0, 10.0], [10.0, 11.0], [11.0, 10.0]])
    train_y = np.array([0, 0, 1, 1, 1])
    queries = np.array([[0.5, 0.5], [9.0, 9.0]])
    out = knn_classify(train_X, train_y, queries, 2)
    assert out.tolist() == [0, 1]
    assert np.issubdtype(out.dtype, np.integer)
    assert out.shape == (2,)


def test_knn_classify_majority_beats_nearest():
    train_X = np.array([[0.0], [2.0], [2.5], [-3.0]])
    train_y = np.array([5, 2, 2, 5])
    # Nearest is label 5, but 2 of the 3 nearest are label 2.
    assert knn_classify(train_X, train_y, np.array([[0.4]]), 3).tolist() == [2]


def test_knn_classify_vote_tie_smallest_label():
    train_X = np.array([[1.0], [-1.0], [5.0]])
    train_y = np.array([3, 1, 0])
    assert knn_classify(train_X, train_y, np.array([[0.0]]), 2).tolist() == [1]


def test_knn_classify_distance_tie_smaller_index_first():
    # Index 1 and 2 are equally far; k=2 takes indices 0 and 1, so labels 4 and 4.
    train_X = np.array([[0.0], [1.0], [-1.0]])
    train_y = np.array([4, 4, 0])
    assert knn_classify(train_X, train_y, np.array([[0.0]]), 2).tolist() == [4]


def test_knn_classify_many_distance_ties():
    # Every index not divisible by 3 is at distance 0 from the query: 26 tied points.
    # The 9 tied points with the smallest indices are 1, 2, 4, 5, 7, 8, 10, 11, 13.
    train_X = np.zeros((40, 1))
    train_X[::3] = 1.0
    train_y = np.zeros(40, dtype=int)
    train_y[[7, 8, 10, 11, 13]] = 2
    assert knn_classify(train_X, train_y, np.zeros((1, 1)), 9).tolist() == [2]


@pytest.mark.parametrize("k", [0, -1, 4])
def test_knn_classify_invalid_k(k):
    with pytest.raises(ValueError):
        knn_classify(np.ones((3, 2)), np.array([0, 1, 0]), np.ones((1, 2)), k)


def test_knn_classify_mismatched_labels():
    with pytest.raises(ValueError):
        knn_classify(np.ones((3, 2)), np.array([0, 1]), np.ones((1, 2)), 1)


@given(st.integers(1, 4).flatmap(lambda d: st.tuples(
    hnp.arrays(np.float64, st.tuples(st.integers(1, 12), st.just(d)),
               elements=st.integers(-4, 4).map(float)),
    hnp.arrays(np.float64, st.tuples(st.integers(1, 4), st.just(d)),
               elements=st.integers(-4, 4).map(float)))), st.data())
def test_knn_classify_property(Xq, data):
    X, Q = Xq
    y = data.draw(hnp.arrays(np.int64, len(X), elements=st.integers(0, 3)))
    k = data.draw(st.integers(1, len(X)))
    out = knn_classify(X, y, Q, k)
    assert out.shape == (len(Q),)
    for qi, q in enumerate(Q):
        d = ((X - q) ** 2).sum(axis=1)
        nearest = sorted(range(len(X)), key=lambda i: (d[i], i))[:k]
        votes = np.bincount(y[nearest], minlength=4)
        assert out[qi] == int(np.argmax(votes))


# --- VectorIndex --------------------------------------------------------------------------


def test_index_example():
    index = VectorIndex(dim=2)
    assert len(index) == 0
    index.add(["east", "north", "west"], np.array([[1.0, 0.0], [0.0, 2.0], [-3.0, 0.0]]))
    assert len(index) == 3
    results = index.search(np.array([1.0, 1.0]), k=2)
    assert [doc_id for doc_id, _ in results] == ["east", "north"]
    s = 1 / np.sqrt(2)
    assert results[0][1] == pytest.approx(s)
    assert results[1][1] == pytest.approx(s)
    assert all(type(score) is float for _, score in results)


def test_index_scores_are_cosine_not_dot_product():
    index = VectorIndex(dim=2)
    index.add(["long", "aligned"], np.array([[100.0, 30.0], [1.0, 1.0]]))
    results = index.search(np.array([1.0, 1.0]), k=2)
    assert [doc_id for doc_id, _ in results] == ["aligned", "long"]
    assert results[0][1] == pytest.approx(1.0)


def test_index_add_in_several_batches():
    index = VectorIndex(dim=3)
    index.add(["a"], np.array([[1.0, 0.0, 0.0]]))
    index.add(["b", "c"], np.array([[0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]))
    assert len(index) == 3
    assert index.search(np.array([0.0, 0.0, 5.0]), k=1)[0][0] == "c"


def test_index_k_larger_than_index_returns_all():
    index = VectorIndex(dim=1)
    index.add(["a", "b"], np.array([[1.0], [-1.0]]))
    assert [doc_id for doc_id, _ in index.search(np.array([1.0]), k=10)] == ["a", "b"]


def test_index_empty_search():
    assert VectorIndex(dim=4).search(np.ones(4), k=3) == []


def test_index_ties_in_insertion_order():
    index = VectorIndex(dim=2)
    index.add(["p", "q"], np.array([[0.0, 1.0], [1.0, 0.0]]))
    index.add(["r"], np.array([[0.0, 3.0]]))
    results = index.search(np.array([1.0, 1.0]), k=3)
    assert [doc_id for doc_id, _ in results] == ["p", "q", "r"]


def test_index_zero_query_gives_zero_scores():
    index = VectorIndex(dim=2)
    index.add(["a", "b"], np.array([[1.0, 0.0], [0.0, 1.0]]))
    assert index.search(np.zeros(2), k=2) == [("a", 0.0), ("b", 0.0)]


def test_index_stores_a_copy():
    index = VectorIndex(dim=2)
    vectors = np.array([[1.0, 0.0], [0.0, 1.0]])
    index.add(["a", "b"], vectors)
    vectors[:] = [[0.0, 1.0], [1.0, 0.0]]  # the caller reuses their array
    assert index.search(np.array([1.0, 0.0]), k=1)[0][0] == "a"


def test_index_does_not_modify_inputs():
    index = VectorIndex(dim=2)
    vectors = np.array([[3.0, 4.0], [0.0, 2.0]])
    query = np.array([3.0, 0.0])
    v0, q0 = vectors.copy(), query.copy()
    index.add(["a", "b"], vectors)
    index.search(query, k=2)
    np.testing.assert_array_equal(vectors, v0)
    np.testing.assert_array_equal(query, q0)


@pytest.mark.parametrize("ids, vectors", [
    (["a", "b"], np.ones((3, 2))),       # count mismatch
    (["a"], np.ones((1, 3))),            # wrong dim
    (["a"], np.ones(2)),                 # not 2-D
    (["x"], np.ones((1, 2))),            # duplicate of an existing id
    (["a", "a"], np.ones((2, 2))),       # duplicate within the batch
])
def test_index_add_invalid_leaves_index_unchanged(ids, vectors):
    index = VectorIndex(dim=2)
    index.add(["x"], np.array([[1.0, 0.0]]))
    with pytest.raises(ValueError):
        index.add(ids, vectors)
    assert len(index) == 1
    assert index.search(np.array([0.0, 1.0]), k=5) == [("x", 0.0)]


@pytest.mark.parametrize("k", [0, -2])
def test_index_search_invalid_k(k):
    index = VectorIndex(dim=2)
    index.add(["a"], np.ones((1, 2)))
    with pytest.raises(ValueError):
        index.search(np.ones(2), k)


def test_index_search_wrong_query_dim():
    index = VectorIndex(dim=2)
    index.add(["a"], np.ones((1, 2)))
    with pytest.raises(ValueError):
        index.search(np.ones(3), 1)


@given(st.integers(1, 4).flatmap(lambda d: st.tuples(
    hnp.arrays(np.float64, st.tuples(st.integers(1, 10), st.just(d)),
               elements=st.integers(-3, 3).map(float)),
    hnp.arrays(np.float64, d, elements=st.integers(-3, 3).map(float)))), st.data())
def test_index_property(Vq, data):
    V, q = Vq
    k = data.draw(st.integers(1, len(V) + 2))
    ids = [f"doc{i}" for i in range(len(V))]
    index = VectorIndex(dim=V.shape[1])
    index.add(ids, V)
    results = index.search(q, k)

    def cos(v):
        nv, nq = np.linalg.norm(v), np.linalg.norm(q)
        return 0.0 if nv == 0 or nq == 0 else float(v @ q / (nv * nq))

    scores = [cos(v) for v in V]
    assert len(results) == min(k, len(V))
    got_scores = [s for _, s in results]
    assert got_scores == sorted(got_scores, reverse=True)
    for doc_id, score in results:
        assert score == pytest.approx(scores[ids.index(doc_id)], abs=1e-9)
    # every result is at least as good as every vector left out
    left_out = set(ids) - {doc_id for doc_id, _ in results}
    for doc_id in left_out:
        assert scores[ids.index(doc_id)] <= got_scores[-1] + 1e-9


# --- end to end ---------------------------------------------------------------------------


def test_search_documents_end_to_end():
    docs = {
        "fish": "Salmon swim up the river to spawn. The river is full of fish.",
        "bank": "The bank raised interest rates on loans and savings accounts.",
        "money": "Saving money: open a savings account and avoid loans with high interest.",
        "cook": "Grill the salmon with lemon. Fish cooks fast.",
    }
    ids = list(docs)
    texts = list(docs.values())
    vocab = build_vocab(texts)
    matrix = tfidf(bag_of_words(texts, vocab))
    index = VectorIndex(dim=len(vocab))
    index.add(ids, matrix)

    def ask(question):
        query = bag_of_words([question], vocab)[0]
        return [doc_id for doc_id, _ in index.search(query, k=2)]

    assert set(ask("interest on loans and savings")) == {"bank", "money"}
    assert set(ask("salmon fish")) == {"fish", "cook"}


# --- constraints --------------------------------------------------------------------------


@pytest.mark.parametrize("name", ["top_k", "knn_classify"])
def test_no_python_loops(name):
    calls = {
        "top_k": lambda: top_k(np.ones((2, 3)), 2),
        "knn_classify": lambda: knn_classify(np.ones((3, 2)), np.array([0, 1, 1]),
                                             np.ones((2, 2)), 2),
    }
    calls[name]()  # must be implemented before the loop check means anything
    assert_no_loops(getattr(search, name))


def test_inputs_not_modified():
    x = rng.normal(size=(3, 5))
    X, y, Q = rng.normal(size=(6, 2)), np.array([0, 1, 1, 2, 0, 2]), rng.normal(size=(2, 2))
    copies = [a.copy() for a in (x, X, y, Q)]
    top_k(x, 2)
    knn_classify(X, y, Q, 3)
    for a, c in zip((x, X, y, Q), copies, strict=True):
        np.testing.assert_array_equal(a, c)
