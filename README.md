# code-copilot

A pull request review bot for Swift codebases. It looks for bugs by following
relationships in the code (callers, protocol conformances, overrides), not only
by retrieving text that looks similar to the diff.

> **Status: planning.** The specs and roadmap are written. No feature is
> implemented yet.

## What it will do

- **Index** a Swift repository into searchable symbols and a code graph.
- **Review** a GitHub pull request and comment on likely bugs, line by line.
- **Serve** the same code search to AI coding tools through an MCP server.
- **Measure** whether graph-based retrieval finds more bugs than plain RAG.

The first target codebase is
[home-assistant/iOS](https://github.com/home-assistant/iOS). The bot runs on a
fork and never comments on the upstream repository.

## Planned stack

| Area | Tools |
| --- | --- |
| Parsing | tree-sitter |
| Retrieval | Qdrant (dense + BM25), reranker, code graph |
| Orchestration | LangGraph |
| Interfaces | CLI, FastAPI, MCP |
| Evaluation and tracing | custom bug-detection metrics, Ragas, Langfuse |
| Delivery | Docker, GitHub Actions |

## Docs

- [Specs](docs/specs.md): scope, architecture, experiment design, risks
- [Roadmap](docs/roadmap.md): milestones and what "done" means for each
