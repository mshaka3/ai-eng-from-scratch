import string

import pytest
from hypothesis import given
from hypothesis import strategies as st

from testkit import load_solution

sol = load_solution(__file__)
Tokenizer, CharTokenizer, WordTokenizer = sol.Tokenizer, sol.CharTokenizer, sol.WordTokenizer
count_tokens, longest = sol.count_tokens, sol.longest


# --- the Protocol -------------------------------------------------------------------------

def test_tokenizer_is_protocol_with_methods():
    assert getattr(Tokenizer, "_is_protocol", False)
    assert callable(getattr(Tokenizer, "encode", None))
    assert callable(getattr(Tokenizer, "decode", None))


def test_runtime_checkable_structural():
    class Duck:
        def encode(self, text):
            return []

        def decode(self, ids):
            return ""

    class NotADuck:
        def encode(self, text):
            return []

    assert isinstance(Duck(), Tokenizer)
    assert not isinstance(NotADuck(), Tokenizer)
    assert not isinstance("text", Tokenizer)


@pytest.mark.parametrize("cls", ["CharTokenizer", "WordTokenizer"])
def test_implementations_do_not_inherit_protocol(cls):
    assert Tokenizer not in getattr(sol, cls).__mro__


def test_implementations_satisfy_protocol():
    assert isinstance(CharTokenizer("ab"), Tokenizer)
    assert isinstance(WordTokenizer.from_corpus(["a b"]), Tokenizer)


# --- CharTokenizer ------------------------------------------------------------------------

def test_char_encode_decode():
    t = CharTokenizer("abc ")
    assert t.encode("cab a") == [2, 0, 1, 3, 0]
    assert t.decode([2, 0, 1, 3, 0]) == "cab a"


def test_char_empty():
    t = CharTokenizer("ab")
    assert t.encode("") == []
    assert t.decode([]) == ""


def test_char_empty_vocab():
    t = CharTokenizer("")
    assert t.vocab_size == 0
    assert t.encode("") == []
    with pytest.raises(ValueError):
        t.encode("a")
    with pytest.raises(ValueError):
        t.decode([0])


@pytest.mark.parametrize("vocab", ["aa", "abca", "  "])
def test_char_duplicate_vocab(vocab):
    with pytest.raises(ValueError):
        CharTokenizer(vocab)


def test_char_unknown_character():
    with pytest.raises(ValueError):
        CharTokenizer("abc").encode("abd")


@pytest.mark.parametrize("bad", [[3], [-1], [0, 1, 99], [-3]])
def test_char_decode_out_of_range(bad):
    with pytest.raises(ValueError):
        CharTokenizer("abc").decode(bad)


def test_char_vocab_size_read_only():
    t = CharTokenizer("abcd")
    assert t.vocab_size == 4
    with pytest.raises(AttributeError):
        t.vocab_size = 10


def test_char_unicode():
    t = CharTokenizer("hélowrd 🙂ö")
    s = "hölé 🙂"
    assert t.decode(t.encode(s)) == s


@given(st.text(alphabet=string.ascii_letters + " .,", min_size=0, max_size=50))
def test_char_roundtrip_property(text):
    t = CharTokenizer(string.ascii_letters + " .,")
    ids = t.encode(text)
    assert len(ids) == len(text)
    assert all(0 <= i < t.vocab_size for i in ids)
    assert t.decode(ids) == text


# --- WordTokenizer ------------------------------------------------------------------------

def test_word_vocab_sorted_ids_start_at_one():
    t = WordTokenizer.from_corpus(["the cat sat", "the  dog\tran\n"])
    # sorted: cat dog ran sat the -> 1..5
    assert t.encode("cat dog ran sat the") == [1, 2, 3, 4, 5]
    assert t.vocab_size == 6


def test_word_from_corpus_is_classmethod_returning_instance():
    t = WordTokenizer.from_corpus(["a"])
    assert isinstance(t, WordTokenizer)


def test_word_unknown_maps_to_zero():
    t = WordTokenizer.from_corpus(["a b"])
    assert t.encode("a z b") == [1, 0, 2]
    assert t.decode([1, 0, 2]) == "a <unk> b"


@pytest.mark.parametrize("text", ["", "   ", "\n\t "])
def test_word_blank_text(text):
    assert WordTokenizer.from_corpus(["a"]).encode(text) == []


def test_word_whitespace_runs_and_decode_single_spaces():
    t = WordTokenizer.from_corpus(["x y"])
    assert t.encode("  x\n\n y\t") == [1, 2]
    assert t.decode(t.encode("  x\n\n y\t")) == "x y"


def test_word_case_sensitive():
    t = WordTokenizer.from_corpus(["Cat cat"])
    assert t.vocab_size == 3
    assert t.encode("Cat cat") == [1, 2]  # "Cat" < "cat" in str ordering


@pytest.mark.parametrize("bad", [[3], [-1], [1, 7]])
def test_word_decode_out_of_range(bad):
    t = WordTokenizer.from_corpus(["a b"])
    with pytest.raises(ValueError):
        t.decode(bad)


def test_word_empty_corpus():
    t = WordTokenizer.from_corpus([])
    assert t.vocab_size == 1
    assert t.encode("anything here") == [0, 0]


def test_word_from_corpus_accepts_generator():
    t = WordTokenizer.from_corpus(s for s in ["b a", "c"])
    assert t.encode("a b c") == [1, 2, 3]


def test_word_vocab_size_read_only():
    t = WordTokenizer.from_corpus(["a"])
    with pytest.raises(AttributeError):
        t.vocab_size = 5


words = st.text(alphabet=string.ascii_lowercase, min_size=1, max_size=6)


@given(st.lists(st.lists(words, max_size=8), max_size=5))
def test_word_roundtrip_property(corpus_words):
    corpus = [" ".join(ws) for ws in corpus_words]
    t = WordTokenizer.from_corpus(corpus)
    distinct = {w for ws in corpus_words for w in ws}
    assert t.vocab_size == len(distinct) + 1
    for text in corpus:
        ids = t.encode(text)
        assert 0 not in ids
        assert t.decode(ids) == text


# --- count_tokens / longest ---------------------------------------------------------------

class SpyTokenizer:
    """One token per character; any Tokenizer must work, not just ours."""

    def encode(self, text):
        return list(range(len(text)))

    def decode(self, ids):
        return "x" * len(ids)


def test_count_tokens():
    t = WordTokenizer.from_corpus(["a b c"])
    assert count_tokens(["a b", "c", "", "a a a"], t) == 6


def test_count_tokens_empty_and_generator():
    assert count_tokens([], SpyTokenizer()) == 0
    assert count_tokens((s for s in ["ab", "cde"]), SpyTokenizer()) == 5


def test_count_tokens_works_with_any_tokenizer():
    assert count_tokens(["abc"], CharTokenizer("abc")) == 3


def test_longest():
    t = SpyTokenizer()
    assert longest(["ab", "abcd", "abc"], t) == "abcd"


def test_longest_tie_first_wins():
    assert longest(["xx", "yy", "z"], SpyTokenizer()) == "xx"
    assert longest(["z", "yy", "xx"], SpyTokenizer()) == "yy"


def test_longest_empty():
    assert longest([], SpyTokenizer()) is None
    assert longest(iter([]), SpyTokenizer()) is None


def test_longest_one_shot_generator():
    assert longest((s for s in ["a", "abc", "ab"]), SpyTokenizer()) == "abc"


def test_longest_tokens_not_characters():
    t = WordTokenizer.from_corpus(["a b c"])
    assert longest(["aaaaaaaa", "a b c"], t) == "a b c"

