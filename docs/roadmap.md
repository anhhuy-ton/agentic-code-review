# Roadmap

Milestones are in build order, and each one ends in something that can be shown.
Evaluation comes before the server, so that decisions are based on measurements.
See [specs](specs.md) for the details.

## M0: Project setup

- [x] Repository and package skeleton
- [x] Specs and roadmap

## M1: Index and search

- [ ] Split code and docs into overlapping text chunks
- [ ] Embeddings with a content-hash cache
- [ ] Updates by comparing file hashes: added, modified, deleted and renamed
- [ ] Test that step-by-step updates match an index built from scratch
- [ ] Hybrid search in Qdrant
- [ ] Usage search with ripgrep
- [ ] CLI commands `index` and `search`
- [ ] Tests and lint in GitHub Actions

**Done when:** a search in a Python and a Swift repository returns relevant code
with file and line.

## M2: Dataset and baseline

- [ ] Build five cases and decide the final dataset size
- [ ] Complete and review the dataset
- [ ] Minimal review graph with structured findings and verification
- [ ] Evaluation runner with caching and Langfuse tracing
- [ ] Results for variants A (diff only), B (hybrid search) and C (+ usages)

**Done when:** one command reproduces the baseline on the development set.

## M3: Knowledge base and agentic retrieval

- [ ] File summaries and module overviews, updated only for changed files
- [ ] Git history as a searchable layer
- [ ] Results for variant D (+ knowledge base), including its build cost
- [ ] Bounded agentic retrieval and results for variant E
- [ ] Final run on the test set, with error analysis

**Done when:** the research question is answered with numbers.

## M4: Server and review bot

- [ ] FastAPI server, Redis queue and worker
- [ ] GitHub App with signature checks and duplicate handling
- [ ] Knowledge base update on pushes to the default branch, and a check before
  each review
- [ ] Temporary overlay for the files a pull request changes
- [ ] Line comments, with dry-run as the default
- [ ] Budgets, timeouts and clear failure messages
- [ ] Docker image with `api` and `worker` roles, and a Docker Compose setup
- [ ] Measure memory needs

**Done when:** opening a pull request in a test repository produces useful
comments without manual steps.

## M5: Autofix

- [ ] Patch generation with scope, size and syntax checks
- [ ] Fix branch, CI result and up to three attempts
- [ ] `/agent apply` with permission and commit checks
- [ ] Fix success rate on Python cases

**Done when:** a fix that passed CI can be applied to a pull request with one
comment.

## M6: LLMOps, MCP and release

- [ ] Evaluation gate in CI
- [ ] Prompt injection test set
- [ ] Feedback from reactions and applied fixes
- [ ] MCP over HTTP with `search_code`, `grep` and `read_file`
- [ ] Versioned Docker image on GitHub Container Registry, for AMD64 and ARM64
- [ ] Setup guide: keys, GitHub App, HTTPS, backup and upgrade
- [ ] Deployed demo on a small server
- [ ] Report and demo recording

**Done when:** a new team can host the published image by following the README,
and the report is published.

## If time runs short

Cut in this order:

1. Deployed demo (keep the Docker image and the recording)
2. Feedback loop
3. Autofix retries (keep a single attempt)
4. Autofix

Do not cut the knowledge base, the agent, the dataset or the comparison of
variants. They are the point of the project.

## Later

- Reranker, possibly fine-tuned on the collected feedback
- Syntax-aware chunks and a code graph with tree-sitter, if error analysis shows
  a need
- Review of the result after merging with the base branch
- Evaluation data for TypeScript and other languages
- Comparison with PR-Agent as an external baseline
- Fixes outside the diff
