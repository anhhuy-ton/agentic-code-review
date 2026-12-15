import pytest

from agentic_code_review.rag.chunks import Chunk, split_text


def make_text(count):
    return "".join(f"line {number}\n" for number in range(1, count + 1))


def line_ranges(chunks):
    return [(chunk.start_line, chunk.end_line) for chunk in chunks]


@pytest.mark.parametrize(
    ("count", "expected"),
    [
        (0, []),
        (1, [(1, 1)]),
        (60, [(1, 60)]),
        (61, [(1, 60), (51, 61)]),
        (110, [(1, 60), (51, 110)]),
        (111, [(1, 60), (51, 110), (101, 111)]),
    ],
)
def test_line_ranges(count, expected):
    assert line_ranges(split_text("a.py", make_text(count))) == expected


@pytest.mark.parametrize(("size", "overlap"), [(60, 10), (5, 0), (5, 4), (1, 0)])
def test_rules_hold_for_every_length(size, overlap):
    for count in range(1, 200):
        lines = make_text(count).splitlines(keepends=True)

        chunks = split_text("a.py", "".join(lines), size, overlap)

        covered = set()
        for chunk in chunks:
            numbers = range(chunk.start_line, chunk.end_line + 1)
            assert len(numbers) <= size
            assert chunk.text == "".join(lines[number - 1] for number in numbers)
            assert not covered.issuperset(numbers), "a chunk only repeats covered lines"
            covered.update(numbers)
        assert covered == set(range(1, count + 1))

        for previous, following in zip(chunks, chunks[1:], strict=False):
            assert previous.end_line - following.start_line + 1 == overlap


def test_chunk_has_path_lines_and_text():
    chunks = split_text("src/a.py", "a\nb\nc\n", size=2, overlap=1)

    assert chunks == [Chunk("src/a.py", 1, 2, "a\nb\n"), Chunk("src/a.py", 2, 3, "b\nc\n")]


@pytest.mark.parametrize(
    ("text", "end_line"),
    [
        ("a\nb", 2),
        ("a\nb\n", 2),
        ("a\r\nb\r\n", 2),
        ("\n", 1),
        ("a\n\n", 2),
        # Git does not end a line at any of these characters.
        ("a\fb\vc\x85d e\rf\n", 1),
    ],
)
def test_line_endings_are_kept_and_counted_like_git(text, end_line):
    assert split_text("a.py", text) == [Chunk("a.py", 1, end_line, text)]


@pytest.mark.parametrize(
    ("size", "overlap", "name"),
    [
        (0, 0, "size"),
        (-1, 0, "size"),
        (10, -1, "overlap"),
        (10, 10, "overlap"),
        (10, 11, "overlap"),
    ],
)
def test_settings_that_cannot_work_are_rejected(size, overlap, name):
    with pytest.raises(ValueError, match=f"^{name} must be"):
        split_text("a.py", "a\n", size, overlap)
