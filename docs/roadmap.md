# Roadmap

Milestones are in build order, and each one ends in something that can be shown.
The dataset and baseline come before the bot, so that design decisions are
based on measurements. See [specs](specs.md) for the details.

## M0: Project setup

- [x] Repository and package skeleton
- [x] Specs and roadmap

## M1: Index and search

- [ ] Parse Swift and chunk by symbol
- [ ] Store dense and BM25 vectors in Qdrant
- [ ] CLI commands `index` and `search`
- [ ] Incremental re-indexing
- [ ] Tests and lint in GitHub Actions

**Done when:** `home-assistant/iOS` can be indexed at a given commit, and a
search returns relevant symbols with file and line.

## M2: Dataset and baseline

- [ ] Collect and filter bug-fix pull requests
- [ ] Build reversed pull requests with labels
- [ ] Split into development and test sets
- [ ] Minimal review step with structured findings
- [ ] Evaluation runner with response caching and Langfuse tracing
- [ ] Results for variants A (diff only), B (dense) and C (dense + BM25)

**Done when:** one command reproduces the baseline results on the development
set.

## M3: Graph retrieval and experiment

- [ ] Build the code graph and check edge accuracy on a sample
- [ ] Expand from changed symbols through the graph
- [ ] Add the reranker
- [ ] Results for variants D and E
- [ ] Final run on the test set, with error analysis

**Done when:** the hypothesis is supported or rejected with numbers.

## M4: Review bot

- [ ] LangGraph pipeline with the verify step
- [ ] Dry-run mode
- [ ] Line comments on pull requests in the fork
- [ ] FastAPI service that reacts to pull request events

**Done when:** opening a pull request in the fork produces useful line comments
without manual steps.

## M5: MCP, delivery and report

- [ ] MCP server with `search_code`, `find_references` and `review_diff`
- [ ] Docker Compose setup for the full stack
- [ ] Small evaluation run in CI to catch regressions
- [ ] Hosted demo
- [ ] Experiment report and demo recording

**Done when:** a new user can run the project from the README, and the report is
published.

## If time runs short

Cut in this order:

1. Hosted demo (keep Docker Compose and the recording)
2. Automatic trigger (run reviews from the CLI)
3. Incremental re-indexing

Do not cut the dataset, the baseline or the graph comparison. They are the point
of the project.

## Later

- More languages
- Learning team conventions from past review comments
- Agentic, multi-step retrieval as another variant
- Concurrency and memory review for Swift
