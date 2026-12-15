# Roadmap

Milestones are in build order, and each one ends in something that can be shown.
Evaluation comes before the server, so that decisions are based on measurements.
See [specs](specs.md) for the details.

## M0: Project setup

- [x] Repository and package skeleton
- [x] Specs and roadmap

## M1: Index and search

- [ ] Trial: check symbol and call extraction on sample Python and Swift files
- [ ] Language adapters for Python and Swift
- [ ] Chunks and embeddings with a content-hash cache
- [ ] Hybrid search in Qdrant
- [ ] CLI commands `index` and `search`
- [ ] Tests and lint in GitHub Actions

**Done when:** a search in a Python and a Swift repository returns relevant
symbols with file and line.

## M2: Dataset and baseline

- [ ] Build five cases and decide the final dataset size
- [ ] Complete and review the dataset
- [ ] Minimal review graph with structured findings and verification
- [ ] Evaluation runner with caching and Langfuse tracing
- [ ] Results for variants A (diff only) and B (hybrid search)

**Done when:** one command reproduces the baseline on the development set.

## M3: Code graph and agentic retrieval

- [ ] Build the graph and check 50 edges per language
- [ ] Results for variant C (hybrid search + graph)
- [ ] Bounded agentic retrieval and results for variant D
- [ ] Final run on the test set, with error analysis

**Done when:** the research question is answered with numbers.

## M4: Server and review bot

- [ ] FastAPI server, Redis queue and worker
- [ ] GitHub App with signature checks and duplicate handling
- [ ] Line comments, with dry-run as the default
- [ ] Budgets, timeouts and clear failure messages
- [ ] Docker Compose setup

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
- [ ] MCP server with `search_code` and `find_references`
- [ ] Deployed demo on a small server
- [ ] Report and demo recording

**Done when:** a new user can run the project from the README, and the report is
published.

## If time runs short

Cut in this order:

1. Deployed demo (keep Docker Compose and the recording)
2. Feedback loop
3. Autofix retries (keep a single attempt)
4. Autofix

Do not cut the dataset, the baseline or the comparison of variants. They are the
point of the project.

## Later

- Reranker, possibly fine-tuned on the collected feedback
- Links between files that often change together in git history
- Review of the result after merging with the base branch
- Full support for TypeScript and other languages
- Comparison with PR-Agent as an external baseline
- Fixes outside the diff
