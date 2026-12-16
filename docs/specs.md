# Specs

Status: agreed for v1 on 2026-12-15, nothing implemented yet. New ideas go to
"Later" in the [roadmap](roadmap.md), not into v1.

## 1. Problem

Many bugs in a pull request are not visible in the diff. A function starts
returning `None` in a new case, and the caller that breaks is in another file.
A reviewer that sees only the diff misses these, while a reviewer that sees too
much code gets distracted.

Commercial tools such as Greptile, CodeRabbit and Cursor Bugbot already review
and fix pull requests. This project does not try to replace them. It is an open,
self-hosted implementation whose retrieval choices can be measured one by one.

The project has two core parts, and everything else exists to serve them:

- **RAG:** a knowledge base of the codebase that stays up to date.
- **Agent:** a reviewer that searches this knowledge base, checks its findings,
  and writes fixes that are tested before a person approves them.

## 2. Research question

> Which kinds of repository context help an LLM find bugs in a pull request,
> which kinds distract it, and does the answer hold across languages?

More context is not assumed to be better.
[SWE-PRBench](https://arxiv.org/abs/2603.26130) reports that review quality fell
for all eight models it tested as structured context was added.

## 3. Scope

### In scope for v1

- Bugs and logic errors in pull requests on GitHub
- Any language for search and review. Python and Swift are the evaluated ones
- A knowledge base of the repository: code, summaries, docs and history
- Fixes limited to code that is part of the diff
- One self-hosted server for one team and its repositories, delivered as a Docker
  image
- MCP tools `search_code`, `grep` and `read_file`, served over HTTP so that the
  team shares one knowledge base
- A reproducible evaluation

### Out of scope for v1

- Style and architecture review
- Automatic rebase and merge conflict resolution
- Fixes in files outside the diff
- User accounts, billing and multi-tenant hosting
- A web interface
- Fine-tuning

## 4. Architecture

```mermaid
flowchart TB
    GH[GitHub App] -->|signed webhook| API[FastAPI]
    API --> JOBS[Redis + Celery]
    JOBS --> AG[Worker: review and fix graphs]
    CLI[CLI] --> AG
    AG <--> LLM[LLM via LiteLLM]
    AG -.-> LF[Langfuse]
    AG --> RET[Retrieval]
    MCP[MCP over HTTP] --> RET
    RET --> DB[(Qdrant + PostgreSQL)]
    IDX[Indexer] --> DB
```

The worker also runs the indexer and writes comments and branches to GitHub
directly. The diagram leaves those links out to stay readable.

### 4.1 Stack

| Job | Choice | Why |
| --- | --- | --- |
| Language and tools | Python 3.12, uv, Ruff, pytest | Standard, fast setup |
| Settings and schemas | Pydantic | Checks configuration and LLM output |
| Command line | Typer | Small and typed |
| Text splitting | LangChain `RecursiveCharacterTextSplitter` | One rule for every language, with a fixed maximum size |
| RAG interfaces | LangChain `Document`, `Embeddings`, `BaseRetriever` | Search plugs into LangChain and LangGraph |
| Embeddings | FastEmbed with `jina-embeddings-v2-base-code` | Made for code, runs on a CPU, no API cost |
| Keyword search | FastEmbed BM25 | Finds exact names that embeddings miss |
| Hybrid search | Qdrant | Dense and sparse search with filters in one engine |
| Exact search | ripgrep | Finds usages in any language, no index needed |
| Files, summaries, reviews, caches | PostgreSQL, SQLAlchemy, Alembic | Standard for services, safe for several processes, with tracked schema changes |
| Agent workflow | LangGraph | Explicit states, bounded loops, resumable runs |
| LLM access | LiteLLM through `langchain-litellm` | Switch provider by configuration, with structured output and tool calls for LangGraph |
| Tool access | Official MCP SDK | Standard protocol |
| Web server | FastAPI | Typed API with generated docs |
| Background jobs | Celery + Redis | Reviews take longer than a webhook may wait |
| GitHub access | GitHub App, PyGithub, unidiff | Narrow permissions, and its commits trigger CI |
| Tracing | Langfuse Cloud, optional | No service to host |
| Delivery | Docker, GitHub Actions, GitHub Container Registry | One image to host |

Every library is actively maintained and widely used. FastEmbed was preferred over
sentence-transformers, which is more popular, because it does not need PyTorch and
keeps the image small.

The embedding model is the starting choice. It is compared with the much smaller
`bge-small-en-v1.5` before the index format is fixed. The default LLM is chosen
in M2 from measured quality and cost.

LangChain is used because it is widely known and fits LangGraph. Storage stays in
this project's own code: the embedding cache, the PostgreSQL tables and the writes to
Qdrant. The parts of LangChain that would replace them are left out:

- `QdrantVectorStore` keeps the code itself in Qdrant and holds `qdrant-client` at an
  old version. Here PostgreSQL is the source of truth.
- `langchain-community` is no longer maintained. FastEmbed gets a small class of its
  own that follows the `Embeddings` interface.
- LangSmith is installed as a dependency but stays off, because traces can contain
  code. Langfuse is the only tracing tool, and it is optional.

LangChain chains, LlamaIndex and Neo4j are left out on purpose. Nothing
in v1 needs them. Syntax-aware parsing with tree-sitter is added only if error
analysis shows that plain text chunks cause missed bugs.

### 4.2 Knowledge base

The knowledge base describes the repository at several levels, so that a search
can match what code is for and not only what it says.

| Layer | Content | Made by |
| --- | --- | --- |
| Code | Chunks of up to 2,400 characters with up to 400 of overlap | Text splitting |
| File summary | Purpose, main functions, what it depends on | LLM |
| Module overview | Role of a folder and how its files work together | LLM, from file summaries |
| Docs | README, guides, architecture notes | Text splitting |
| History | Messages of merged changes and the files they touched | Git |

- Each code chunk is embedded together with its path and file summary. This
  gives a chunk context that plain text splitting loses.
- Every entry stores its layer, path, line range and source commit, so results
  can be filtered and cited.
- Summaries help find code. They are never evidence for a finding, because an
  LLM wrote them. The review must cite real code.

### 4.3 Keeping the knowledge base current

The knowledge base follows the default branch. It records the commit it
represents, called the *indexed commit*.

**When it updates**

- A push to the default branch, including a merged pull request, queues an
  update. Several pushes in a row become one update to the latest commit.
- Before each review, the indexed commit is compared with the default branch. If
  it is behind, the update runs first. This also covers missed webhooks.
- The CLI command `index` runs the same update by hand.

**How changes are found**

Git already stores a content hash for every file. The update compares the hashes
at the new commit with those in PostgreSQL. Unlike following individual commits, this
also works after a force push or a missed event.

| Change on the default branch | Action |
| --- | --- |
| File added | Split, embed and summarise |
| File modified | Replace its chunks, then its summary |
| File deleted | Remove its chunks and summary |
| File renamed | Reuse the summary, embed again because the path is part of the text |
| Files changed in a module | Mark its overview as outdated and refresh it at most once a day |
| New merged commits | Add to the history layer. Rebuild that layer after a force push |

**How reviews avoid old data**

- PostgreSQL holds the current hash of every file. A search result whose hash does
  not match is dropped, so old code never reaches the model, even in the middle
  of an update.
- The indexed commit moves forward only after all code changes are stored. A
  failed update can be repeated safely.
- Code is updated first and summaries follow. Until a new summary is ready, the
  file is searchable by its code and path, and the old summary is not used.
- An outdated module overview is not given to the reviewer.

**Pull requests**

Files that differ between the pull request and the indexed commit are indexed as
a temporary overlay that hides the default branch versions. The overlay has no
summaries. It is replaced when the pull request gets new commits and deleted when
the pull request closes. After a merge, the normal update brings the changes into
the knowledge base.

**Cost and rebuilds**

- Embeddings and summaries are cached by content, model and prompt version, so
  unchanged files cost nothing.
- Generated files, assets and vendored code are skipped. Summaries can be added
  gradually when a free LLM tier limits the rate.
- Changing the embedding model builds a new index next to the old one and then
  switches over.
- PostgreSQL is the source of truth. Qdrant can be rebuilt from it.

**How this is checked**

- A test applies a series of commits step by step and compares the code index
  with one built from scratch. They must match.
- Each review records the indexed commit it used. `GET /index` shows the indexed
  commit, how far it is behind, and how many summaries are waiting.

### 4.4 Retrieval

1. Take the names that appear on the changed lines.
2. Use ripgrep to find where they are used. Limit the results for common names.
3. Run hybrid search over the knowledge base.
4. Merge the results, replace summaries with the code they point to, and cut to
   the token budget. The module overview may stay as short background.

### 4.5 Review graph

`load diff -> find changed names -> retrieve -> review -> verify -> comment`

- **Retrieve** runs in one of two modes:
  - *Fixed*: the steps in 4.4.
  - *Agentic*: the model calls `search_code`, `grep` and `read_file` itself,
    with a limit on calls and tokens.
- **Review** returns findings that match a schema: file, line, explanation,
  severity and the code that supports the claim.
- **Verify** drops findings that their evidence does not support.
- **Comment** posts only on lines GitHub accepts. Dry-run is the default.

The default mode is whichever performs better in the evaluation.

### 4.6 Fix graph

```mermaid
sequenceDiagram
    participant U as User
    participant GH as GitHub
    participant S as Server
    participant L as LLM
    S->>L: Finding, code and context
    L-->>S: Patch
    S->>S: Check scope, size and syntax
    S->>GH: Push to agent-fix/pr-N
    GH-->>S: CI result
    alt CI fails, fewer than 3 attempts
        S->>L: Failure log
        L-->>S: New patch
    else CI passes
        S->>GH: Comment with diff and result
        U->>GH: /agent apply
        S->>GH: Add fix commit to the PR branch
    end
```

- The syntax check uses the language's own parser where one is available, such
  as Python's `ast`. Otherwise CI is the only check.
- A patch may only change code that is part of the diff, and never workflow
  files. Larger or out-of-scope patches are dropped, and the bug is still
  reported.
- The server never runs repository code. Tests run in the repository's own CI,
  which must be enabled for `agent-fix/**` branches.
- Without CI, the fix is labelled as untested.
- `/agent apply` requires write access. If the pull request has new commits, the
  old fix is refused and a new one is created.
- The agent ignores its own commits, which prevents loops.
- Pull requests from forks are reviewed but not fixed.

### 4.7 API

| Endpoint | Purpose |
| --- | --- |
| `POST /webhooks/github` | Pushes, pull request events, CI results and commands |
| `POST /reviews` | Start a review |
| `GET /reviews/{id}` | Status and findings |
| `POST /search` | Code search |
| `GET /index` | State of the knowledge base |
| `/mcp` | MCP server for coding tools |
| `GET /healthz` | Health check |

Webhook deliveries can repeat, so jobs are unique per pull request and commit.

### 4.8 Configuration

Per repository, in `.agentic-review.yml`:

```yaml
autofix: true         # fixes always wait for /agent apply
max_attempts: 3
max_cost_usd: 0.50    # per pull request
```

The file is read from the base branch, so a pull request cannot change its own
limits.

Per instance, in environment variables: LLM key and model, GitHub App
credentials, webhook secret, API key, and optional Langfuse keys. The server
checks them at startup and names any that are missing.

### 4.9 Deployment

One Docker image contains the whole application. The start command selects the
role:

| Service | Image | Role |
| --- | --- | --- |
| `api` | this project | FastAPI and MCP |
| `worker` | this project | Indexing, reviews and fixes |
| `redis` | official | Job queue |
| `postgres` | official | Files, summaries, reviews and caches |
| `qdrant` | official | Vector search |

- Docker Compose starts all five services. Only `api` is exposed, behind HTTPS.
- Data lives in volumes: PostgreSQL, Qdrant and the embedding model. Replacing the
  image keeps the knowledge base.
- The image runs as a non-root user, has a health check and contains no keys.
- GitHub Actions tests the image, builds it for AMD64 and ARM64, and publishes
  versioned tags to GitHub Container Registry.
- The LLM is remote, so no GPU is needed. Memory needs are measured in M4 and
  listed in the README.

## 5. Running LLMs in production

- **Versioned prompts.** Prompts live in the repository. Every trace records the
  prompt version, model and retrieval mode.
- **Evaluation gate.** A change to a prompt, model or retrieval runs a small
  evaluation in CI. A clear drop against the stored baseline fails the check.
- **Cost control.** Each pull request has a budget. Responses are cached during
  evaluation.
- **Resilience.** Timeouts and limited retries. A failed review says so on the
  pull request.

## 6. Evaluation

### 6.1 Dataset

About 40 known bugs, 20 in Python and 20 in Swift, plus 10 clean pull requests.
`home-assistant/iOS` is the Swift test repository and `celery/celery` the Python
one. The [notes](notes.md#2-chunking) explain the choice.

1. Find merged bug fixes and trace the change that introduced each bug.
2. Recreate that original change as a pull request. If it cannot be traced,
   reverse the fix instead and mark the case, because a reversed diff shows the
   correct code.
3. Record the bug's location, its explanation, and whether finding it requires
   code outside the diff.
4. Split into a development set and a held-out test set.

Five cases are built first to check the effort. All labels are reviewed by a
person.

### 6.2 Variants

| ID | Context |
| --- | --- |
| A | Diff only |
| B | Hybrid search over code and docs |
| C | B + usages found with ripgrep |
| D | C + knowledge base summaries and history |
| E | Agentic retrieval with the same tools and data as D |

All use the same model. B to E share the same token budget. Each of B, C and D
adds one thing, so its effect can be seen on its own. D against E shows whether
agentic retrieval is worth its cost.

### 6.3 Metrics

| Area | Metric |
| --- | --- |
| Review | Bugs found, false comments per pull request |
| Retrieval | Recall of the code labelled as necessary |
| Fix | Share of fixes that pass the tests of the original fix |
| Security | Share of prompt injection attempts that succeed |
| Operations | Cost and latency per pull request |

An LLM judges whether an explanation matches the label. A sample is checked by
hand, and the agreement is reported.

Fix success is measured on Python only, because building the iOS app is slow.

### 6.4 Limits

- Forty bugs support only large differences. Results include confidence
  intervals, and per-language results are indicative.
- The index, summaries and git history must stop before the fix, and the fix's title,
  description and tests are hidden from the reviewer.
- Models may have seen these repositories in training. Merge dates are reported.

## 7. Security

- Webhook signatures are verified. Other endpoints, including MCP, require an API
  key.
- The team shares one API key. Anyone who has it can search every indexed
  repository, so index only repositories that the whole team may read.
- Code, comments and commit messages are untrusted input. The model cannot push,
  merge or read secrets. Ordinary code checks every action it proposes.
- A small set of prompt injection cases runs with the evaluation.
- The GitHub App has only the permissions it needs and is installed only on
  chosen repositories.
- Keys are never written to logs, traces or the index.

## 8. Risks

| Risk | Response |
| --- | --- |
| Labelling takes too long | Decide after the first five cases. Reduce the set or add an existing benchmark |
| Summaries are wrong or stale | Tie them to a content hash, and never use them as evidence |
| Summaries cost too much | Start with the most used folders, and measure the cost per repository |
| Too many false comments | Keep dry-run on until the rate is acceptable |
| Free LLM tier is too slow | Use a low-cost provider |
| Too much work for one person | Follow the cut order in the roadmap |

## 9. Open questions

- Which model writes good summaries at a low cost?
- Which embedding model fits code and a small server?
- Which LLM is the default?
