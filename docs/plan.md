# Implementation plan

How to build v1, one component at a time. The [specs](specs.md) hold the design
and the [roadmap](roadmap.md) holds the milestones.

## How to use this plan

Each component is an MVP: build the simplest version that passes the checkpoint, then go
on. Improvements go to "Later" in the roadmap.

Each component has four parts:

- **Build:** the steps.
- **Learn:** the idea behind it. Parts marked *by hand first* are written without
  a framework once, to understand what the framework does.
- **Checkpoint:** what must be true before going on. It can be run or shown.
- **Explain:** questions to answer in your own words. If an answer is missing,
  go back before going on.

Each issue gets its own branch and pull request. After a component, write a few lines in
`docs/notes.md`: what was decided, what was measured and what was surprising.

## Code layout

```text
src/agentic_code_review/
  config.py    settings from environment variables
  cli.py       commands: index, search, review, mcp
  rag/         files, chunks, embeddings, vectors, search
  review/      context, review, checks, agent, fixes
  llm/         LLM client
  db/          tables and connection
  github/      GitHub App, diffs, comments
  server/      FastAPI app and Celery worker
migrations/    created by Alembic in component 3
evals/         questions, bugs, reports
tests/         one file per module, such as test_chunks.py for rag/chunks.py
```

Imports go in one direction:

```mermaid
flowchart LR
    ENTRY[cli, server, evals] --> REVIEW[review]
    ENTRY --> RAG[rag]
    ENTRY --> GH[github]
    REVIEW --> RAG
    REVIEW --> LLM[llm]
    RAG --> LLM
    RAG --> DB[db]
    REVIEW --> DB
```

- **Entry points are thin.** They read input, call `rag` or `review`, and show the result.
  The same code then works in the CLI, the worker, the MCP server and the evaluation.
- **Logic and services are separate.** Splitting, merging rankings and checking findings are
  plain functions that need no database or network, so their tests are fast.
- **Services are passed in as arguments.** Tests can then use a fake embedding model or LLM.
- **A module is added when its component needs it.** There are no empty files or base
  classes for later.

---

## M1: RAG

### 1. Project base

- [x] **Build:** uv project, settings, Typer CLI, Ruff, pytest, GitHub Actions
- **Learn:** typed settings, and failing early with a clear message
- **Checkpoint:** CI is green, and a missing required key is named at startup
- **Explain:** why are settings checked at startup and not at first use?

### 2. Chunking

- [ ] **Build:** list files from Git, skip generated and binary files, split into
  chunks of about 60 lines with 10 lines of overlap, keep path and line range
- [ ] Split with LangChain instead: up to 2,400 characters with up to 400 of overlap,
  with separators for Python, Swift and Markdown. Keep the first splitter until
  component 4 has compared both
- **Learn:** how chunk size and overlap change what can be found
- **Checkpoint:** a test shows that the chunks of a file cover every line, and
  each chunk points back to the right lines. Lines without text may be left out
- **Explain:** what is lost when a function is cut in half? What does a chunk that
  is too large do to its embedding?

### 3. Embeddings and storage

- [ ] **Build:** Compose file with PostgreSQL and Qdrant, tables for repositories, files
  and chunks, vectors with FastEmbed behind LangChain's `Embeddings` interface, a Qdrant
  collection, and the `index` command. Each run replaces the whole repository
- **Learn:** embeddings, cosine similarity, migrations
- **Checkpoint:** `celery/celery` is indexed with one command, and a search with the
  vector of a chunk returns that chunk first
- **Explain:** why does each embedding model need its own collection? Why keep the code in
  PostgreSQL and the vectors in Qdrant?

### 4. Hybrid search

- [ ] **Build:** BM25 vectors, merging both rankings, a LangChain retriever, and the
  `search` command
- [ ] Write 20 sample questions about Celery with the expected files
- [ ] Compare both splitters and both embedding models. Keep LangChain unless its recall
  is clearly lower, and remove the other splitter
- **Learn:** dense and sparse search, reciprocal rank fusion *by hand first*, then
  Qdrant's version
- **Checkpoint:** a table of recall@5 and recall@10 for dense, BM25 and hybrid
- **Explain:** show one question that only dense search answers and one that only BM25
  answers. Why merge ranks and not scores?

### 5. Exact search

- [ ] **Build:** `grep` with ripgrep and `read_file`, with limits on results and paths
- **Learn:** tool design: small inputs, short outputs, useful errors
- **Checkpoint:** usages of a known function are found, and a path outside the repository
  is refused
- **Explain:** when is exact search better than embeddings?

### 6. Updates

- [ ] **Build:** compare the Git hash of each file, index only new and changed files, and
  remove deleted ones
- **Learn:** incremental indexing, and operations that are safe to repeat
- **Checkpoint:** after a change to three files, only those are embedded, and the index
  equals one built from scratch
- **Explain:** why compare hashes and not follow each commit?

> **M1 result:** `acr search` on a real repository, with a recall table.

---

## M2: Review and evaluation

### 7. LLM client

- [ ] **Build:** LiteLLM through `langchain-litellm`, output checked by a schema, one
  retry, recorded cost, and optional Langfuse traces
- **Learn:** structured output, tokens and cost, and why output must be checked
- **Checkpoint:** invalid output is retried once and then reported, and the cost of a call
  is shown
- **Explain:** what should happen when the model returns a line that does not exist?

### 8. Review

- [ ] **Build:** read a diff, get context from a fixed search, ask for findings, check
  them with code, and print them with the `review` command
- **Learn:** prompt design, a limit on context, and checking claims against evidence
- **Checkpoint:** one known bug is reviewed with and without context by changing only an
  option, and every finding points to real code
- **Explain:** what does the check remove, and what can it not catch?

### 9. Evaluation

- [ ] **Build:** five known bugs first, then 15 bugs and 5 clean pull requests from Celery
- [ ] A command that runs a context mode on them and writes a report with bugs found, false
  comments, cost and time
- **Learn:** precision and recall, separating development and test cases, small samples
- **Checkpoint:** one command creates the report for the modes *none* and *fixed*
- **Explain:** how could the answer leak into the diff, the index or the prompt?

> **M2 result:** a first report, and a list of missed bugs with the likely reason.

---

## M3: Agent

### 10. File summaries

- [ ] **Build:** a short LLM summary for each source file in Celery's main package, stored
  in PostgreSQL and searchable as an extra layer
- **Learn:** adding context that the code does not say
- **Checkpoint:** the recall table has a new row with summaries, and their cost is known
- **Explain:** why may a summary help to find code but never serve as evidence?

### 11. Agent

- [ ] **Build:** a loop in which the model calls `search_code`, `grep` and `read_file`, with
  a limit on calls
- [ ] Move the review into LangGraph
- **Learn:** the agent loop *by hand first*, in plain Python, then LangGraph
- **Checkpoint:** the agent always stops within its limit, and its tool calls can be read
  afterwards
- **Explain:** what does LangGraph give you that the plain loop did not?

### 12. Comparison

- [ ] **Build:** run *none*, *fixed* and *agent* once on the test cases and write the report
- **Learn:** reading results honestly
- **Checkpoint:** the report answers the question in the specs, with cost and limits
- **Explain:** when is the agent worth its extra cost?

> **M3 result:** the core of the project is complete: RAG, an agent and numbers.

---

## M4: Product

### 13. API and worker

- [ ] **Build:** FastAPI with a health check, a Celery worker with Redis, and a table for
  reviews
- **Learn:** background jobs, and jobs that may arrive twice
- **Checkpoint:** a job returns at once and finishes in the worker, and the same job twice
  creates one review
- **Explain:** what happens if the worker stops during a review?

### 14. GitHub App

- [ ] **Build:** an app with minimal permissions, a signature check, reading the diff, and
  comments on the right lines
- **Learn:** webhook security and short-lived tokens
- **Checkpoint:** opening a pull request in a test repository produces comments, and a
  wrong signature is rejected
- **Explain:** why an app and not a personal access token?

### 15. Docker image

- [ ] **Build:** one image for `api` and `worker`, and a Compose file with all services
- **Learn:** layers, volumes, and containers that do not run as root
- **Checkpoint:** `docker compose up -d` gives a working server, and data survives a new
  image
- **Explain:** what is in the image, what is in a volume and what is in the environment?

> **M4 result:** a self-hosted reviewer that comments on a real pull request.

---

## M5: Fixes, MCP and release

### 16. Fixes

- [ ] **Build:** `/fix` as a reply to a finding creates a patch, checks it, and opens a pull
  request into the original branch
- **Learn:** separating what a model proposes from what code allows
- **Checkpoint:** a fix for a known bug is opened in a test repository and its CI runs. A
  patch to another file is refused, and so is a user without write access
- **Explain:** why are these checks in code and not in the prompt?

### 17. MCP

- [ ] **Build:** `acr mcp` with `search_code`, `grep` and `read_file`
- **Learn:** the MCP protocol, and sharing tools between agents
- **Checkpoint:** Claude Code answers a question about an indexed repository
- **Explain:** what does MCP add, compared with calling the functions directly?

### 18. Release

- [ ] **Build:** a published image, a setup guide, the final report and a short demo video
- **Learn:** explaining trade-offs to people who did not build it
- **Checkpoint:** someone else starts the server by following the README only
- **Explain:** what would you change with ten times more repositories?

> **M5 result:** v1 is released.
