import random

import pytest

from agentic_code_review.rag.chunks import Chunk, split_text_with_langchain

TWO_FUNCTIONS = """\
def f():
    a = 1
    return a


def g():
    b = 2

    return b
"""


def line_ranges(chunks):
    return [(chunk.start_line, chunk.end_line) for chunk in chunks]


def check_rules(path, text, size, overlap):
    """Check what must hold for every text, and return the chunks."""
    lines = text.split("\n")
    chunks = split_text_with_langchain(path, text, size, overlap)

    covered = set()
    for chunk in chunks:
        assert chunk.text.strip(), "a chunk contains only whitespace"
        assert len(chunk.text) <= size, "a chunk is too long"
        named = "\n".join(lines[chunk.start_line - 1 : chunk.end_line])
        assert chunk.text in named, "a chunk is not at the lines it names"
        covered.update(range(chunk.start_line, chunk.end_line + 1))

    for number, line in enumerate(lines, 1):
        assert number in covered or not line.strip(), f"line {number} is in no chunk"
    return chunks


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("a.py", [(1, 3), (6, 9)]),
        ("A.PY", [(1, 3), (6, 9)]),
        # Without a known language, the blank line inside g is as good as any other.
        ("a.txt", [(1, 7), (9, 9)]),
        ("Makefile", [(1, 7), (9, 9)]),
    ],
)
def test_the_extension_decides_where_to_cut(path, expected):
    chunks = split_text_with_langchain(path, TWO_FUNCTIONS, size=60, overlap=0)

    assert line_ranges(chunks) == expected


def test_indentation_and_line_numbers():
    text = "class A:\n\n    def f(self):\n        pass\n\n    def g(self):\n        pass\n"

    chunks = split_text_with_langchain("a.py", text, size=34, overlap=0)

    assert chunks == [
        Chunk("a.py", 1, 1, "class A:"),
        Chunk("a.py", 3, 4, "    def f(self):\n        pass"),
        Chunk("a.py", 6, 7, "    def g(self):\n        pass"),
    ]


def test_overlap():
    chunks = split_text_with_langchain("a.py", "a1\na2\na3\na4\na5", size=9, overlap=3)

    assert line_ranges(chunks) == [(1, 3), (3, 5)]


@pytest.mark.parametrize("text", ["", "\n", " \n\t\n  ", "\r\n\r\n"])
def test_no_chunks_without_text(text):
    assert split_text_with_langchain("a.py", text) == []


@pytest.mark.parametrize(
    ("text", "start_line", "end_line", "expected"),
    [
        ("a", 1, 1, "a"),
        ("a\nb", 1, 2, "a\nb"),
        ("\n\n  a\n", 3, 3, "  a"),
        ("a\r\n\r\n  b\r\n", 1, 3, "a\r\n\r\n  b"),
    ],
)
def test_small_files_are_one_chunk(text, start_line, end_line, expected):
    chunks = split_text_with_langchain("a.py", text)

    assert chunks == [Chunk("a.py", start_line, end_line, expected)]


def test_parts_of_a_long_line_have_the_same_line_number():
    # Every character is different, so a missing one is noticed.
    long_line = "".join(chr(0x4E00 + number) for number in range(6000))

    chunks = check_rules("a.py", f"first\n{long_line}\nlast\n", size=2400, overlap=400)

    parts = [chunk.text for chunk in chunks if chunk.start_line == chunk.end_line == 2]
    assert len(parts) >= 3
    assert set(long_line) <= set("".join(parts))


@pytest.mark.parametrize("path", ["a.py", "a.swift", "a.md", "a.txt"])
def test_rules_hold_for_random_text(path):
    rng = random.Random(24)
    breaks = ["\n", " ", "\n\n", "\r\n", "\n    ", "\ndef ", "\nfunc ", "\n## "]
    for _ in range(1000):
        # Every word is different, because LangChain finds the start of a chunk by search.
        words = [chr(0x4E00 + number) * rng.randint(1, 50) for number in range(30)]
        text = "".join(rng.choice(breaks) + word for word in words)
        size = rng.randint(30, 90)
        overlap = rng.randrange(size)
        try:
            check_rules(path, text, size, overlap)
        except AssertionError as error:
            pytest.fail(f"{error}\ntext={text!r}, size={size}, overlap={overlap}")


@pytest.mark.parametrize(
    ("size", "overlap", "name"),
    [(0, 0, "size"), (10, -1, "overlap"), (10, 10, "overlap")],
)
def test_settings_that_cannot_work_are_rejected(size, overlap, name):
    with pytest.raises(ValueError, match=f"^{name} must be"):
        split_text_with_langchain("a.py", "a\n", size, overlap)
