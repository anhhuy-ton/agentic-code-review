# Specs

Status: simplified to an MVP on 2026-12-16. New ideas go to "Later" in the
[roadmap](roadmap.md), not into v1.

## 1. Purpose

This is a project for learning and for a portfolio. It shows how to build a RAG
system and an agent, how to measure them, and how to run them behind a real GitHub
App. It does not try to replace tools such as CodeRabbit or Greptile.

Three rules keep it small:

- **Every part gets its simplest useful version first.** It works from start to end
  before anything is improved.
- **The stack stays broad and the requirements stay small.** Each tool is used for
  one clear job.
- **Extra work needs a reason.** A number or a real problem must ask for it.

The problem it works on: many bugs in a pull request are not visible in the diff. A
function starts returning `None`, and the caller that breaks is in another file.

## 2. Question

> Does context from the repository help an LLM find bugs in a pull request, and is an
> agent that searches by itself better than a fixed search?

The dataset is small, so the answer is an observation and not a proof.

## 3. Scope

### In scope for v1

- Index a Git repository and search it by meaning, keyword and exact text
- Review a pull request and comment on likely bugs
- An agent that searches the repository with tools
- A fix on request, as a pull request that a person merges
- A small evaluation on one Python repository
- A GitHub App, one server in Docker, and an MCP server for coding tools

### Out of scope for v1

- Style review, merge conflicts, and fixes in files outside the diff
- User accounts, several teams and a web interface
- High availability, scaling and zero-downtime changes
- Evaluation in more than one language. Search and review still accept any language

## 4. Architecture

```mermaid
flowchart LR
    GH[GitHub App] -->|webhook| API[FastAPI]
    API -->|job| W[Celery worker]
    CLI[CLI] --> CORE
    W --> CORE[Index, search, review]
    MCP[MCP server] --> CORE
    CORE <--> LLM[LLM via LiteLLM]
    CORE <--> DB[(PostgreSQL + Qdrant)]
```

The worker also writes comments and fix branches to GitHub. The CLI, the worker, the
MCP server and the evaluation call the same code.

### 4.1 Stack

| Job | Choice | Why |
| --- | --- | --- |
| Language and tools | Python 3.12, uv, Ruff, pytest | Standard, fast setup |
| Settings and schemas | Pydantic | Checks configuration and LLM output |
| Command line | Typer | Small and typed |
| Text splitting | LangChain `RecursiveCharacterTextSplitter` | Cuts at functions and classes where the language is known, with a fixed maximum size |
| RAG interfaces | LangChain `Document`, `Embeddings`, `BaseRetriever` | Search plugs into LangChain and LangGraph |
| Embeddings | FastEmbed with `jina-embeddings-v2-base-code` | Made for code, runs on a CPU, no API cost |
| Keyword search | FastEmbed BM25 | Finds exact names that embeddings miss |
| Hybrid search | Qdrant | Dense and sparse search with filters in one engine |
| Exact search | ripgrep | Finds usages in any language, no index needed |
| Files, chunks, summaries, reviews | PostgreSQL, SQLAlchemy, Alembic | Standard for services, with tracked schema changes |
| Agent workflow | LangGraph | Explicit states and bounded loops |
| LLM access | LiteLLM through `langchain-litellm` | Switch provider by configuration, with structured output and tool calls |
| Tool access | Official MCP SDK | Standard protocol |
| Web server | FastAPI | Typed, small |
| Background jobs | Celery + Redis | Reviews take longer than a webhook may wait |
| GitHub access | GitHub App, PyGithub, unidiff | Narrow permissions |
| Tracing | Langfuse Cloud, optional | Shows each prompt and tool call, no service to host |
| Delivery | Docker, GitHub Actions, GitHub Container Registry | One image to host |

This project writes to PostgreSQL and Qdrant with its own code. Some parts of
LangChain are not used:

- `QdrantVectorStore` stores the code in Qdrant and holds `qdrant-client` at an old
  version. Here PostgreSQL holds the code.
- `langchain-community` is no longer maintained. A small class connects FastEmbed to
  the `Embeddings` interface.
- LangSmith is installed as a dependency but stays off, because traces can contain
  code.

### 4.2 Knowledge base

| Layer | Content | Made by |
| --- | --- | --- |
| Code and docs | Chunks of up to 2,400 characters with up to 400 of overlap | Text splitting |
| File summary | A few sentences on what a file is for | LLM |

- PostgreSQL stores repositories, files with their Git hash, chunks and summaries.
- Qdrant stores one point per chunk or summary: the vectors, and the path and lines.
- The path is embedded together with the text.
- Summaries only help to find a file. The reviewer sees its code, because an LLM wrote
  the summary and it may be wrong.
- If Qdrant is lost or the model changes, the repository is indexed again.

### 4.3 Updates

- The index follows the default branch and stores the commit it represents.
- An update compares the Git hash of every file with PostgreSQL. New and changed files
  are indexed again, deleted ones are removed, and the others are left alone. A
  renamed file counts as deleted and new.
- The commit is saved last, so a failed update can simply run again.
- An update runs on `acr index` and before each review.

**Pull requests** are not indexed. A review reads changed files at the commit of the
pull request, and drops search results from those files because they may be old.

### 4.4 Search

1. Search dense and BM25 vectors, and merge both rankings.
2. Find usages of changed names with ripgrep.
3. Keep the best results that fit a fixed size.

### 4.5 Review

`load diff -> get context -> review -> check -> report`

- **Get context** has three modes, which the evaluation compares:
  - *none*: only the diff
  - *fixed*: the steps in 4.4
  - *agent*: the model calls `search_code`, `grep` and `read_file` itself, with a limit
    on calls
- **Review** returns findings in a fixed schema: file, line, explanation and the code
  that supports it.
- **Check** is plain code. It drops findings whose line is not in the diff or whose
  quoted code does not exist.
- **Report** prints the findings, or posts them as comments on the pull request.

### 4.6 Fix

```mermaid
sequenceDiagram
    participant U as User
    participant GH as GitHub
    participant S as Server
    participant L as LLM
    U->>GH: /fix, as a reply to a finding
    GH->>S: webhook
    S->>L: finding and code
    L-->>S: patch
    S->>S: patch applies and stays inside the changed files
    S->>GH: branch and pull request into the original branch
    GH->>GH: CI runs the tests
    U->>GH: reviews and merges
```

There is one attempt per request. Only users with write access can ask for a fix. The
server never runs code from the repository and never merges.

### 4.7 Server

| Endpoint | Purpose |
| --- | --- |
| `POST /webhooks/github` | Pull request events and the `/fix` comment |
| `GET /healthz` | Health check |

The webhook checks the signature, adds a job and returns. PostgreSQL allows one review
per pull request and commit, so a repeated webhook does nothing.

All settings are environment variables and are checked at startup. Docker Compose
starts `api`, `worker`, `redis`, `postgres` and `qdrant`, and keeps data in volumes.

The MCP server runs on the developer's machine with `acr mcp` and offers the same three
tools as the agent.

## 5. Evaluation

**Search:** 20 questions with the expected files. The measure is recall@5 and recall@10.

**Review:** 15 known bugs and 5 clean pull requests from `celery/celery`. The
[notes](notes.md#2-chunking) explain the choice.

1. Find a merged bug fix and check by hand that it fixes a real bug.
2. Reverse the fix to get a pull request that adds the bug.
3. Write down the file, the lines and one sentence that explains the bug.

Five bugs are used while writing prompts. The other ten and the clean pull requests are
used only for the final comparison of the three modes.

| Measure | How |
| --- | --- |
| Bugs found | The finding is on the right lines, and a person agrees with the explanation |
| False comments | Findings on clean pull requests |
| Cost and time | Recorded for every review |

**Limits:** the sample is small, and a reversed fix is easier to spot than a real
change. The model may also have seen Celery in training. The report says so, shows raw
counts and does not claim small differences.

## 6. Security

- Webhook signatures are verified.
- Code and comments are untrusted input. The model can only search and read. Normal
  code writes comments and branches after checking the output.
- `read_file` and `grep` cannot leave the repository.
- The GitHub App has only the permissions it needs.
- Keys are never written to logs.
- Each review has a limit on calls and cost.

## 7. Risks

| Risk | Response |
| --- | --- |
| The project gets too large | Finish the simplest version of each component, then move on |
| Labelling takes too long | Decide after the first five bugs |
| Too many false comments | Only print the findings until the rate is acceptable |
| LLM cost | Use a low-cost model, and summarise only part of a repository |

## 8. Open questions

- Which LLM is the default?
- Which embedding model fits code and a small server?
