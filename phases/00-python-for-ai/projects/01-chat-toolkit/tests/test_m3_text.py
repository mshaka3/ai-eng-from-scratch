import itertools
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

import chat_toolkit.text as text_module
from chat_toolkit.text import batched, chunk_text, read_jsonl
from testkit import assert_not_imported


class Counting:
    """An iterator that counts how many items have been pulled from it, and explodes if
    more than `limit` are pulled (catches accidental eager consumption)."""

    def __init__(self, source, limit=10_000):
        self._it = iter(source)
        self.pulled = 0
        self.limit = limit

    def __iter__(self):
        return self

    def __next__(self):
        if self.pulled >= self.limit:
            raise AssertionError("consumed too many items: not lazy")
        item = next(self._it)
        self.pulled += 1
        return item


def is_iterator(obj):
    return iter(obj) is obj and hasattr(obj, "__next__")


# --- batched ------------------------------------------------------------------------------

def test_batched_basic():
    assert list(batched([1, 2, 3, 4, 5], 2)) == [[1, 2], [3, 4], [5]]


def test_batched_exact_multiple():
    assert list(batched(range(6), 3)) == [[0, 1, 2], [3, 4, 5]]


def test_batched_n_larger_than_input():
    assert list(batched("ab", 5)) == [["a", "b"]]


def test_batched_n_one():
    assert list(batched("abc", 1)) == [["a"], ["b"], ["c"]]


def test_batched_empty():
    assert list(batched([], 3)) == []


def test_batched_returns_iterator_of_lists():
    out = batched((x for x in range(3)), 2)
    assert is_iterator(out)
    assert all(type(b) is list for b in out)


@pytest.mark.parametrize("n", [0, -1, -100])
def test_batched_invalid_n_raises_at_call_time(n):
    with pytest.raises(ValueError):
        batched([1, 2, 3], n)


def test_batched_is_lazy():
    src = Counting(range(100))
    out = batched(src, 3)
    assert src.pulled == 0
    assert next(out) == [0, 1, 2]
    assert src.pulled == 3
    assert next(out) == [3, 4, 5]
    assert src.pulled == 6


def test_batched_infinite():
    src = Counting(itertools.count(), limit=50)
    out = batched(src, 4)
    assert [next(out) for _ in range(3)] == [[0, 1, 2, 3], [4, 5, 6, 7], [8, 9, 10, 11]]


def test_batched_does_not_use_itertools_batched():
    assert_not_imported(text_module, ["itertools.batched"])


@given(st.lists(st.integers(), max_size=60), st.integers(min_value=1, max_value=12))
def test_batched_property(items, n):
    out = list(batched(iter(items), n))
    assert [x for b in out for x in b] == items
    assert all(len(b) == n for b in out[:-1])
    if out:
        assert 1 <= len(out[-1]) <= n
    assert len(out) == -(-len(items) // n)


# --- read_jsonl ---------------------------------------------------------------------------

def write(tmp_path, text, name="data.jsonl"):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return p


def test_read_jsonl_basic(tmp_path):
    p = write(tmp_path, '{"a": 1}\n{"b": [1, 2]}\n')
    assert list(read_jsonl(p)) == [{"a": 1}, {"b": [1, 2]}]


def test_read_jsonl_accepts_str_path(tmp_path):
    p = write(tmp_path, '{"a": 1}\n')
    assert list(read_jsonl(str(p))) == [{"a": 1}]


def test_read_jsonl_no_trailing_newline(tmp_path):
    p = write(tmp_path, '{"a": 1}\n{"a": 2}')
    assert list(read_jsonl(p)) == [{"a": 1}, {"a": 2}]


def test_read_jsonl_skips_blank_lines(tmp_path):
    p = write(tmp_path, '\n{"a": 1}\n   \n\t\n{"a": 2}\n\n')
    assert list(read_jsonl(p)) == [{"a": 1}, {"a": 2}]


def test_read_jsonl_empty_file(tmp_path):
    assert list(read_jsonl(write(tmp_path, ""))) == []


def test_read_jsonl_unicode(tmp_path):
    p = write(tmp_path, json.dumps({"t": "héllo 🙂"}, ensure_ascii=False) + "\n")
    assert list(read_jsonl(p)) == [{"t": "héllo 🙂"}]


UTF8_CHECK = """
import sys
sys.path.insert(0, sys.argv[2])
from chat_toolkit.text import read_jsonl
assert list(read_jsonl(sys.argv[1])) == [{"t": "h\\u00e9llo \\U0001f642"}]
"""


def test_read_jsonl_decodes_utf8_whatever_the_default_encoding(tmp_path):
    """JSON Lines files are UTF-8. Runs read_jsonl in a fresh Python whose default encoding
    is ASCII (as on some servers and in Docker images), so a UTF-8 default can't hide the bug."""
    p = write(tmp_path, json.dumps({"t": "héllo 🙂"}, ensure_ascii=False) + "\n")
    script = tmp_path / "check.py"
    script.write_text(UTF8_CHECK, encoding="utf-8")
    project = Path(text_module.__file__).resolve().parents[1]
    env = {**os.environ, "LC_ALL": "C", "PYTHONCOERCECLOCALE": "0", "PYTHONUTF8": "0"}
    result = subprocess.run(
        [sys.executable, "-X", "utf8=0", str(script), str(p), str(project)],
        env=env, capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("bad", ["{not json}", '{"a": 1', "[1, 2]", "3", '"str"', "null"])
def test_read_jsonl_invalid_line_reports_line_number(tmp_path, bad):
    p = write(tmp_path, '{"a": 1}\n\n' + bad + '\n{"a": 2}\n')
    with pytest.raises(ValueError, match=r"line 3\b"):
        list(read_jsonl(p))


def test_read_jsonl_is_lazy_yields_valid_lines_before_error(tmp_path):
    p = write(tmp_path, '{"a": 1}\n{"a": 2}\nBROKEN\n')
    it = read_jsonl(p)
    assert next(it) == {"a": 1}
    assert next(it) == {"a": 2}
    with pytest.raises(ValueError, match=r"line 3\b"):
        next(it)


def test_read_jsonl_missing_file_raises_lazily(tmp_path):
    it = read_jsonl(tmp_path / "nope.jsonl")  # must not raise yet
    assert is_iterator(it)
    with pytest.raises(FileNotFoundError):
        next(it)


def test_read_jsonl_opens_lazily(tmp_path):
    p = tmp_path / "later.jsonl"
    it = read_jsonl(p)  # file does not exist yet
    p.write_text('{"x": 1}\n')
    assert list(it) == [{"x": 1}]


def test_read_jsonl_closes_file_when_exhausted(tmp_path, monkeypatch):
    import builtins

    opened = []
    real_open = builtins.open

    def spy_open(*args, **kwargs):
        f = real_open(*args, **kwargs)
        opened.append(f)
        return f

    monkeypatch.setattr(builtins, "open", spy_open)
    p = write(tmp_path, '{"a": 1}\n')
    p_open_count_before = len(opened)
    assert list(read_jsonl(p)) == [{"a": 1}]
    files = opened[p_open_count_before:]
    assert files, "read_jsonl should open the file with open()"
    assert all(f.closed for f in files)


@given(st.lists(st.dictionaries(st.text(max_size=5), st.integers(), max_size=3), max_size=10))
def test_read_jsonl_roundtrip_property(tmp_path_factory, objs):
    p = tmp_path_factory.mktemp("j") / "x.jsonl"
    p.write_text("".join(json.dumps(o) + "\n" for o in objs), encoding="utf-8")
    assert list(read_jsonl(p)) == objs


# --- chunk_text ---------------------------------------------------------------------------

def test_chunk_example():
    assert list(chunk_text("abcdefgh", 4, 1)) == ["abcd", "defg", "gh"]


def test_chunk_no_overlap():
    assert list(chunk_text("abcdefgh", 3)) == ["abc", "def", "gh"]


def test_chunk_exact_fit_no_extra_window():
    assert list(chunk_text("abcdef", 3)) == ["abc", "def"]
    assert list(chunk_text("abcdefg", 4, 1)) == ["abcd", "defg"]


def test_chunk_text_shorter_than_size():
    assert list(chunk_text("ab", 10, 3)) == ["ab"]


def test_chunk_empty_text():
    assert list(chunk_text("", 5)) == []


def test_chunk_max_overlap():
    assert list(chunk_text("abcd", 2, 1)) == ["ab", "bc", "cd"]


def test_chunk_returns_iterator():
    assert is_iterator(chunk_text("abc", 2))


@pytest.mark.parametrize("size, overlap", [(0, 0), (-1, 0), (3, 3), (3, 4), (3, -1)])
def test_chunk_invalid_args_raise_at_call_time(size, overlap):
    with pytest.raises(ValueError):
        chunk_text("abcdef", size, overlap)


class SliceCountingStr(str):
    """A str that counts how many times it is sliced or indexed."""

    slices = 0

    def __getitem__(self, key):
        type(self).slices += 1
        return str.__getitem__(self, key)


def test_chunk_is_lazy():
    SliceCountingStr.slices = 0
    it = chunk_text(SliceCountingStr("x" * 1000), 4, 2)
    assert SliceCountingStr.slices == 0
    assert next(it) == "xxxx"
    assert SliceCountingStr.slices <= 2, "chunk_text must not build chunks ahead of time"


@given(st.text(max_size=80), st.integers(1, 15), st.data())
def test_chunk_property(text, size, data):
    overlap = data.draw(st.integers(0, size - 1))
    chunks = list(chunk_text(text, size, overlap))
    step = size - overlap
    if not text:
        assert chunks == []
        return
    assert all(len(c) == size for c in chunks[:-1])
    assert 1 <= len(chunks[-1]) <= size
    for i, c in enumerate(chunks):
        assert c == text[i * step: i * step + size]
    # reconstruct: first chunk, then the non-overlapping tail of each next chunk
    rebuilt = chunks[0] + "".join(c[overlap:] for c in chunks[1:])
    assert rebuilt == text
    # last window reaches the end; the one before it does not
    assert (len(chunks) - 1) * step + size >= len(text)
    if len(chunks) > 1:
        assert (len(chunks) - 2) * step + size < len(text)
