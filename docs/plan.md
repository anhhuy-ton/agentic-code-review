# Implementation plan

How to build v1, one component at a time. The [specs](specs.md) hold the design
and the [roadmap](roadmap.md) holds the milestones.

## How to use this plan

Each component has four parts:

- **Build:** the steps.
- **Learn:** the idea behind it. Parts marked *by hand first* are written without
  a framework once, to understand what the framework does.
- **Checkpoint:** what must be true before going on. It can be run or shown.
- **Explain:** questions to answer in your own words. If an answer is missing,
  go back before going on.

Work on one component per branch and merge it when its checkpoint passes. After
each one, write a few lines in `docs/notes.md`: what was decided, what was
measured and what was surprising.

## Code layout

```text
src/agentic_code_review/
  config.py    settings from environment variables
  cli.py       commands: index, search, review, eval
  rag/         chunking, embeddings, storage, search, summaries, updates
  llm/         LLM client, prompts, cost and cache
  agent/       review graph, tools, fix graph
  server/      FastAPI, webhooks, worker, MCP
  github/      GitHub App client, diffs, comments
evals/         dataset, variants, metrics, reports
tests/
```

The `rag` and `agent` packages do not import from `server` or `github`. The CLI,
the server and the evaluation all call the same code.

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
- [ ] Split with LangChain instead: up to 2,400 characters with up to 400 of overlap.
  Keep the first splitter until component 4 has compared both
- **Learn:** how chunk size and overlap change what can be found
- **Checkpoint:** a test shows that the chunks of a file cover every line, and
  each chunk points back to the right lines. Lines without text may be left out
- **Explain:** what is lost when a function is cut in half? What does a chunk that
  is too large do to its embedding?

### 3. Embeddings and storage

- [ ] **Build:** Compose file with PostgreSQL and Qdrant for development, tables for
  files, chunks and cache with SQLAlchemy and Alembic, dense vectors with FastEmbed
  behind LangChain's `Embeddings` interface, a Qdrant collection, and the `index`
  command
- **Learn:** embeddings, cosine similarity, and content hashes as cache keys
- **Checkpoint:** indexing the same commit twice creates no new embeddings, and
  Qdrant can be rebuilt from PostgreSQL
- **Explain:** why is PostgreSQL the source of truth and not Qdrant?

### 4. Hybrid search

- [ ] **Build:** BM25 vectors, splitting names such as `fetchServer` into words,
  merging both rankings, a LangChain retriever, and the `search` command
- [ ] Write 20 sample questions with the expected files, 10 per repository
- [ ] Compare the splitters: lines, LangChain, and LangChain with separators for
  each language. Keep LangChain unless its recall is clearly lower, and remove the
  others
- [ ] Compare the two embedding models on quality, speed and memory
- **Learn:** dense and sparse search, reciprocal rank fusion *by hand first*, then
  Qdrant's version
- **Checkpoint:** a table of recall@5 and recall@10 for dense, BM25 and hybrid
- **Explain:** show one question that only dense search answers and one that only
  BM25 answers. Why merge ranks and not scores?

### 5. Exact search

- [ ] **Build:** `grep` with ripgrep and `read_file`, with limits on results and
  on paths
- **Learn:** tool design: small inputs, short outputs, useful errors
- **Checkpoint:** usages of a known function are found, and a path outside the
  repository is refused
- **Explain:** when is exact search better than embeddings?

### 6. Updates

- [ ] **Build:** compare file hashes between commits, handle added, modified,
  deleted and renamed files, and drop outdated results
- **Learn:** incremental indexing, and operations that are safe to repeat
- **Checkpoint:** after 20 commits applied one by one, the index equals one built
  from scratch. Stopping in the middle and running again gives the same result
- **Explain:** why compare hashes and not follow each commit?

> **M1 result:** search on `home-assistant/iOS` and one Python repository, with a
> recall table.

---

## M2: Evaluation

### 7. LLM client

- [ ] **Build:** LiteLLM through `langchain-litellm`, with schema-checked output,
  timeouts, retries, cache, cost tracking and optional Langfuse traces. Prompts in
  versioned files
- **Learn:** structured output, tokens and cost, and why output must be checked
- **Checkpoint:** invalid output is retried once and then reported. The same call
  a second time costs nothing
- **Explain:** what should happen when the model returns a line that does not
  exist?

### 8. Dataset

- [ ] **Build:** five cases first, then about 40 bugs and 10 clean pull requests,
  with labels and a split into development and test sets
- **Learn:** finding the change that introduced a bug, data leakage, labelling
- **Checkpoint:** every case can be recreated by a script, and a person has
  reviewed every label
- **Explain:** how could the answer leak into the index, the diff or the prompt?

### 9. Review pipeline

- [ ] **Build:** read a diff, find changed names, retrieve, review, verify, and a
  `review` command that only prints
- **Learn:** prompt design, token budgets, and checking claims against evidence
- **Checkpoint:** variants A, B and C run on one case by changing only a setting,
  and every finding points to real code
- **Explain:** what does the verify step remove, and what does it remove by
  mistake?

### 10. Evaluation runner

- [ ] **Build:** run variants on the dataset, compute the metrics with confidence
  intervals, judge explanations with an LLM, and write a report
- [ ] Judge 30 results by hand and compare them with the LLM judge
- [ ] Choose the default LLM
- **Learn:** precision and recall, limits of an LLM judge, small sample sizes
- **Checkpoint:** one command reproduces the report for A, B and C, and the
  agreement with the human labels is known
- **Explain:** is the difference between two variants real or noise?

> **M2 result:** a baseline report, and ten missed bugs sorted by cause:
> retrieval, reasoning or verification.

---

## M3: Knowledge base and agent

### 11. Summaries and history

- [ ] **Build:** file summaries, module overviews and commit history as search
  layers, updated only for changed files
- **Learn:** adding context to chunks before embedding, and search over several
  levels
- **Checkpoint:** the recall table from component 4 has a new row with summaries.
  The cost of building them is recorded
- **Explain:** why may a summary help to find code but never serve as evidence?

### 12. Agent

- [ ] **Build:** a loop in which the model calls `search_code`, `grep` and
  `read_file`, with limits on calls, tokens and cost
- [ ] Move the review into LangGraph
- **Learn:** the agent loop *by hand first*, in plain Python, then LangGraph.
  Stop conditions and repeated calls
- **Checkpoint:** the agent always stops within its limits, and a trace shows every
  tool call. Both versions pass the same tests
- **Explain:** what does LangGraph give you that the plain loop did not?

### 13. Experiment

- [ ] **Build:** variants D and E on the development set, then one final run of all
  variants on the test set
- **Learn:** reading results honestly, and error analysis
- **Checkpoint:** a report answers the research question, including cost, latency
  and limits
- **Explain:** when is the agent worth its extra cost? Which context was a
  distraction?

> **M3 result:** the core of the project is complete: RAG, an agent and evidence.

---

## M4: Product

### 14. API and worker

- [ ] **Build:** FastAPI endpoints, Celery worker with Redis, API key check
- **Learn:** background jobs, and jobs that must not run twice
- **Checkpoint:** the request returns at once, the review finishes in the worker,
  and sending the same job twice creates one review
- **Explain:** what happens if the worker stops during a review?

### 15. GitHub App

- [ ] **Build:** app with minimal permissions, webhook signature check, access
  tokens, reading diffs
- **Learn:** webhook security and short-lived tokens
- **Checkpoint:** a wrong signature is rejected, and a real event from a test
  repository is accepted
- **Explain:** why an app and not a personal access token?

### 16. Review bot

- [ ] **Build:** knowledge base updates on pushes, temporary overlay for pull
  requests, line comments, budget per pull request
- **Learn:** keeping data current, and showing failures to users
- **Checkpoint:** opening a pull request in a test repository produces comments on
  the right lines. New commits do not repeat old comments
- **Explain:** which version of a file does the agent see, and how do you know?

### 17. Docker image

- [ ] **Build:** one image with `api` and `worker` roles, complete Compose file, volumes,
  health checks, non-root user
- **Learn:** small images, layers, and data that outlives a container
- **Checkpoint:** on a clean machine, `docker compose up -d` gives a working
  server. Replacing the image keeps the knowledge base. Memory use is recorded
- **Explain:** what is in the image, what is in a volume and what is in the
  environment?

> **M4 result:** a self-hosted reviewer working on a real repository.

---

## M5: Agent with actions

### 18. Fix generation

- [ ] **Build:** create a patch for a verified finding, and check its scope, size
  and syntax
- **Learn:** separating what a model proposes from what code allows
- **Checkpoint:** patches outside the diff or in workflow files are refused
- **Explain:** why are these checks in code and not in the prompt?

### 19. Test and apply

- [ ] **Build:** fix branch, reading CI results, up to three attempts,
  `/agent apply` with permission and commit checks
- [ ] Measure the share of fixes that pass the original tests, on Python cases
- **Learn:** agent feedback loops, and human approval
- **Checkpoint:** a fix goes from finding to merged commit in a test repository.
  A user without write access is refused, and so is an outdated fix
- **Explain:** how could this loop run forever, and what prevents it?

> **M5 result:** a recording of a bug found, fixed, tested and approved.

---

## M6: Release

### 20. MCP

- [ ] **Build:** MCP over HTTP with `search_code`, `grep` and `read_file`
- **Learn:** the MCP protocol, and sharing tools between agents
- **Checkpoint:** Claude Code answers a question about an indexed repository
  through the server, and a request without a key is refused
- **Explain:** how do these tools differ from those the review agent uses?

### 21. Quality and safety gates

- [ ] **Build:** a small evaluation in CI that fails on a clear drop, and a set of
  prompt injection cases
- **Learn:** regression tests for LLM systems, and untrusted input
- **Checkpoint:** a deliberately bad prompt fails CI. The injection results are in
  the report
- **Explain:** how do you avoid a check that fails at random?

### 22. Release

- [ ] **Build:** versioned image for AMD64 and ARM64, setup guide, final report,
  demo recording
- **Learn:** explaining trade-offs to people who did not build it
- **Checkpoint:** someone else hosts the server by following the README only
- **Explain:** what would you change with ten times more repositories?

> **M6 result:** v1 is released.
