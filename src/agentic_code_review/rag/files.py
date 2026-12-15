"""Read a repository at a commit and find the files worth indexing."""

import subprocess
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

MAX_FILE_BYTES = 500_000

SYMLINK_MODE = "120000"
SUBMODULE_MODE = "160000"

# Compared in lower case.
VENDORED_FOLDERS = {"node_modules", "vendor", "third_party", "pods", "carthage"}
GENERATED_FOLDERS = {"dist", "__pycache__"}
GENERATED_NAMES = {
    "cargo.lock",
    "composer.lock",
    "gemfile.lock",
    "go.sum",
    "package-lock.json",
    "package.resolved",
    "pipfile.lock",
    "pnpm-lock.yaml",
    "podfile.lock",
    "poetry.lock",
    "project.pbxproj",
    "uv.lock",
    "yarn.lock",
}
GENERATED_SUFFIXES = (".min.js", ".min.css", ".map", "_pb2.py", ".pb.go", ".pb.swift")


class GitError(Exception):
    """A Git command failed."""


@dataclass(frozen=True)
class SourceFile:
    path: str
    blob_hash: str
    text: str


@dataclass(frozen=True)
class SkippedFile:
    path: str
    reason: str


def run_git(repo: Path, *args: str) -> bytes:
    result = subprocess.run(["git", "-C", str(repo), *args], capture_output=True)

    if result.returncode != 0:
        raise GitError(result.stderr.decode(errors="replace").strip())

    return result.stdout


def resolve_commit(repo: Path, commit: str) -> str:
    try:
        output = run_git(repo, "rev-parse", "--verify", "--end-of-options", f"{commit}^{{commit}}")
    except GitError as error:
        raise GitError(f"Cannot find commit {commit!r} in {repo}: {error}") from error

    return output.decode().strip()


def skip_reason(path: str, mode: str, size: str) -> str | None:
    """Say why a file is not indexed, from its Git entry alone, or return None."""
    if mode == SYMLINK_MODE:
        return "symbolic link"
    if mode == SUBMODULE_MODE:
        return "submodule"

    *folders, name = PurePosixPath(path.lower()).parts
    if VENDORED_FOLDERS.intersection(folders):
        return "vendored"
    if (
        GENERATED_FOLDERS.intersection(folders)
        or name in GENERATED_NAMES
        or name.endswith(GENERATED_SUFFIXES)
    ):
        return "generated"

    if int(size) > MAX_FILE_BYTES:
        return "too large"
    return None


def is_binary(content: bytes) -> bool:
    """Use the same rule as Git: a NUL byte near the start means binary."""
    return b"\0" in content[:8000]


def list_files(repo: Path, commit: str) -> tuple[list[SourceFile], list[SkippedFile]]:
    """Return the files to index at a commit, and the skipped ones with the reason.

    Everything is read from the commit, so uncommitted changes have no effect.
    """
    files: list[SourceFile] = []
    skipped: list[SkippedFile] = []
    output = run_git(repo, "ls-tree", "-r", "-l", "-z", "--full-tree", resolve_commit(repo, commit))

    for entry in output.split(b"\0"):
        if not entry:
            continue
        info, raw_path = entry.split(b"\t", 1)
        mode, _, blob_hash, size = info.decode().split()
        path = raw_path.decode(errors="surrogateescape")

        reason = skip_reason(path, mode, size)
        if reason:
            skipped.append(SkippedFile(path, reason))
            continue

        content = run_git(repo, "cat-file", "blob", blob_hash)
        if is_binary(content):
            skipped.append(SkippedFile(path, "binary"))
            continue

        # Keep text in other encodings: unknown bytes are replaced, lines stay the same.
        files.append(SourceFile(path, blob_hash, content.decode(errors="replace")))

    return files, skipped
