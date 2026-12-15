import subprocess

import pytest

from agentic_code_review.rag.files import MAX_FILE_BYTES, GitError, SkippedFile, list_files


def git(repo, *args):
    result = subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)
    return result.stdout.decode().strip()


def commit_all(repo):
    git(repo, "add", "--all", "--force")
    git(repo, "commit", "--quiet", "--message", "test")
    return git(repo, "rev-parse", "HEAD")


def write(repo, path, content=b"text\n"):
    file = repo / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(content)


@pytest.fixture
def repo(tmp_path, monkeypatch):
    # Ignore the developer's own Git configuration, such as commit signing.
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for role in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{role}_NAME", "Test")
        monkeypatch.setenv(f"GIT_{role}_EMAIL", "test@example.com")
    path = tmp_path / "repo"
    path.mkdir()
    git(path, "init", "--quiet")
    return path


def test_file_has_path_hash_and_text(repo):
    write(repo, "src/main.py", b"print('hi')\r\n")
    commit = commit_all(repo)

    files, skipped = list_files(repo, commit)

    assert [(file.path, file.text) for file in files] == [("src/main.py", "print('hi')\r\n")]
    assert files[0].blob_hash == git(repo, "rev-parse", "HEAD:src/main.py")
    assert skipped == []


def test_uncommitted_changes_are_ignored(repo):
    write(repo, "changed.py", b"old\n")
    write(repo, "deleted.py")
    commit = commit_all(repo)
    write(repo, "changed.py", b"new\n")
    write(repo, "staged.py")
    git(repo, "add", "staged.py")
    (repo / "deleted.py").unlink()

    files, _ = list_files(repo, commit)

    assert {file.path: file.text for file in files} == {
        "changed.py": "old\n",
        "deleted.py": "text\n",
    }


def test_older_commit_can_be_read(repo):
    write(repo, "a.py", b"old\n")
    old = commit_all(repo)
    write(repo, "a.py", b"new\n")
    commit_all(repo)

    assert list_files(repo, old)[0][0].text == "old\n"
    assert list_files(repo, "HEAD")[0][0].text == "new\n"


@pytest.mark.parametrize("path", ["with space.py", "Grüße/日本語.py", "tab\there.py"])
def test_unusual_paths_work(repo, path):
    write(repo, path)

    files, _ = list_files(repo, commit_all(repo))

    assert [file.path for file in files] == [path]


@pytest.mark.parametrize(
    ("path", "content", "reason"),
    [
        ("logo.png", b"\x89PNG\0\0", "binary"),
        ("large.txt", b"a" * (MAX_FILE_BYTES + 1), "too large"),
        ("uv.lock", b"text\n", "generated"),
        ("App/Package.resolved", b"text\n", "generated"),
        ("web/app.min.js", b"text\n", "generated"),
        ("dist/app.js", b"text\n", "generated"),
        ("web/node_modules/lib/index.js", b"text\n", "vendored"),
        ("Pods/Lib/lib.swift", b"text\n", "vendored"),
    ],
)
def test_file_is_skipped_with_reason(repo, path, content, reason):
    write(repo, path, content)

    assert list_files(repo, commit_all(repo)) == ([], [SkippedFile(path, reason)])


def test_symbolic_link_is_skipped(repo):
    (repo / "link.py").symlink_to("/etc/hosts")

    assert list_files(repo, commit_all(repo)) == ([], [SkippedFile("link.py", "symbolic link")])


def test_submodule_is_skipped(repo):
    write(repo, "a.py")
    commit = commit_all(repo)
    git(repo, "update-index", "--add", "--cacheinfo", f"160000,{commit},libs/other")
    git(repo, "commit", "--quiet", "--message", "submodule")

    _, skipped = list_files(repo, "HEAD")

    assert skipped == [SkippedFile("libs/other", "submodule")]


@pytest.mark.parametrize(
    ("path", "content"),
    [
        ("limit.txt", b"a" * MAX_FILE_BYTES),
        ("empty.py", b""),
        ("vendor.py", b"text\n"),
        ("src/distance/a.py", b"text\n"),
    ],
)
def test_similar_files_are_kept(repo, path, content):
    write(repo, path, content)

    files, skipped = list_files(repo, commit_all(repo))

    assert [file.path for file in files] == [path]
    assert skipped == []


def test_text_in_another_encoding_keeps_its_lines(repo):
    write(repo, "latin.py", "# café\nx = 1\n".encode("latin-1"))

    files, _ = list_files(repo, commit_all(repo))

    assert files[0].text == "# caf�\nx = 1\n"


@pytest.mark.parametrize("commit", ["does-not-exist", "--all"])
def test_unknown_commit_gives_clear_error(repo, commit):
    write(repo, "a.py")
    commit_all(repo)

    with pytest.raises(GitError, match=f"Cannot find commit '{commit}'"):
        list_files(repo, commit)
