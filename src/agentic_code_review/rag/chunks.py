"""Split the text of a file into overlapping chunks of lines."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Chunk:
    """Some lines of a file. Lines start at 1 and the end line is included."""

    path: str
    start_line: int
    end_line: int
    text: str


def split_lines(text: str) -> list[str]:
    """Split at "\\n" only and keep it, so that line numbers match those of Git.

    `str.splitlines` also splits at other characters, such as a form feed.
    """
    lines = [line + "\n" for line in text.split("\n")]
    # The text after the last "\n" is a line without one, or nothing at all.
    last = lines.pop().removesuffix("\n")
    return [*lines, last] if last else lines


def split_text(path: str, text: str, size: int = 60, overlap: int = 10) -> list[Chunk]:
    """Split text into chunks of `size` lines that share `overlap` lines.

    The last chunk may be shorter. An empty text has no chunks.
    """
    if size < 1:
        raise ValueError(f"size must be at least 1, got {size}")
    if not 0 <= overlap < size:
        raise ValueError(f"overlap must be from 0 to {size - 1}, got {overlap}")

    lines = split_lines(text)
    chunks: list[Chunk] = []
    for start in range(0, len(lines), size - overlap):
        end = min(start + size, len(lines))
        chunks.append(Chunk(path, start + 1, end, "".join(lines[start:end])))
        # Stop here, or the next chunk would only repeat lines already covered.
        if end == len(lines):
            break

    return chunks
