# Notes

A few lines after each component of the [plan](plan.md): what was decided, what
was measured and what was surprising.

## 1. Project base

**Decided**

- The database URL is a `SecretStr`, like the LLM key, because it contains a
  password.
- Only `ACR_DATABASE_URL` is required. The LLM settings are optional, because
  only reviews need them.
- Settings are loaded by the commands that need them, not on import. `acr --help`
  and `acr version` work without any configuration.
- GitHub Actions are pinned to a commit SHA, and the workflow can only read the
  repository.

**Measured**

- CI takes about 15 seconds. There are 9 tests.

**Surprising**

- Pydantic reports a missing setting as `database_url`, without the `ACR_` prefix.
  The CLI adds it, so that the message shows the name to set.
- `.env` is read from the current directory. The CLI tests run in a temporary
  directory, otherwise they would use the developer's own `.env`.

## 2. Chunking

**Decided**

- The Python repository for evaluation is `celery/celery`. In the 12 months before
  2026-12-15 it merged 157 pull requests with "fix" in the title that change both
  source and tests. `pytest` had 66 and `poetry` had 61. Of the 157, 43 change
  more than one source file, so finding the bug may need code outside the diff.
  Not every one of them is a real bug, and bugs in retries or chords may be hard
  to label.
- Lines end only at `\n`, as in Git. `str.splitlines` also splits at characters such
  as a form feed, which would shift the line numbers that reviews cite.
- Translations are skipped in Xcode projects, except English. This assumes that
  the source language is English.
- LangChain splits files into chunks of up to 2,400 characters, until component 4
  measures recall. Python, Swift and Markdown files use the separators of their
  language, and other files use the default ones.

**Measured**

Measured with chunks of 60 lines and an overlap of 10, on `celery/celery` at
`0e500e0` and `home-assistant/iOS` at `b0ca079`. Tokens are counted with the
tokenizer of each model.

| | Celery | iOS |
| --- | --- | --- |
| Files kept | 858 | 3,902 |
| Files skipped | 14 | 2,071 |
| Chunks | 4,504 | 10,549 |
| Time to list and read files | 0.1 s | 0.7 s |
| Time to split | 0.02 s | 0.05 s |
| Chunks over 512 tokens (`bge-small-en-v1.5`) | 3,012 (67%) | 5,905 (56%) |
| Chunks over 8,192 tokens (`jina-embeddings-v2-base-code`) | 0 | 0 |

Skipped files by reason:

| | Celery | iOS |
| --- | --- | --- |
| Binary | 11 | 1,746 |
| Translation | 0 | 198 |
| Too large | 0 | 96 |
| Generated | 0 | 16 |
| Image (SVG) | 3 | 10 |
| Symbolic link | 0 | 5 |

Smaller chunks, for Python and Swift files only, with the `bge-small-en-v1.5`
tokenizer:

| Lines per chunk | Chunks, Celery / iOS | Over 512 tokens | Tokens past the limit |
| --- | --- | --- | --- |
| 60 | 2,914 / 9,744 | 73% / 58% | 20% / 17% |
| 40 | 4,679 / 14,917 | 16% / 13% | 3% / 3% |
| 30 | 6,904 / 21,479 | 1% / 1% | under 1% |

The LangChain splitter on the same Celery commit, with up to 2,400 characters and up to
400 of overlap:

| | 60 lines | LangChain |
| --- | --- | --- |
| Chunks | 4,504 | 4,407 |
| Time to split | 0.03 s | 0.12 s |
| Chunks over 512 tokens (`bge-small-en-v1.5`) | 3,012 (67%) | 2,851 (65%) |
| Tokens past the limit | 20% | 19% |
| Longest chunk, in tokens | 2,403 | 1,654 |

Of 10 random LangChain chunks, 8 were understandable on their own. The other two were
methods of the worker's consumer without the name of their class, and a part of a
changelog without its version.

**Surprising**

- Most chunks of 60 lines are too long for `bge-small-en-v1.5`. Comparing the two
  embedding models at this size would also compare how much text each one sees.
- Starting one Git process per file took 113 seconds on iOS. A single
  `git cat-file --batch` process takes under one second.
- Before they were skipped, translations were 21% of all iOS chunks.
- LangChain hardly lowers the number of chunks over 512 tokens. It limits characters, and
  2,400 of them are often more than 512 tokens.

**Open**

- Celery contains private keys in an example and in a test. Such files would be
  sent to the LLM as context for a review. Decide how to handle them before component 8.
