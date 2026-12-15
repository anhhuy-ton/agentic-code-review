# agentic-code-review

A self-hosted agent that reviews GitHub pull requests, looks for bugs using
context from the whole repository, and proposes fixes that a person approves.

> **Status: planning.** The specs and roadmap are written. No feature is
> implemented yet.

## What it will do

- **Review** a pull request and comment on likely bugs, line by line.
- **Fix** a bug on a separate branch, let the repository's CI test it, and apply
  it only when someone with write access comments `/agent apply`.
- **Retrieve** context with hybrid search and a code graph, so it can see
  callers that are not in the diff.
- **Serve** the same search tools to Claude Code, Cursor and other MCP clients.
- **Measure** itself: bugs found, false comments, fix success, cost and latency.

## How it works

```mermaid
flowchart LR
    GH[GitHub App] -->|webhook| API[FastAPI]
    API --> Q[Redis queue]
    Q --> W[Worker]
    W --> R[Retrieval]
    R --> DB[(Qdrant + SQLite)]
    W <--> LLM[LLM provider]
    W -->|comments, fix branch| GH
```

## Planned stack

| Area | Tools |
| --- | --- |
| Parsing | tree-sitter-language-pack |
| Retrieval | Qdrant, FastEmbed, code graph in SQLite |
| Agent | LangGraph, LiteLLM |
| Server | FastAPI, Redis, RQ |
| Evaluation and tracing | pytest-based eval runner, Langfuse |
| Integration | GitHub App, MCP Python SDK |
| Delivery | Docker Compose, GitHub Actions |

Python and Swift are the first languages with full support. Others can be added
through a small adapter.

## Bring your own keys

There are no user accounts. Each person runs their own instance and sets their
keys as environment variables. During a review, the diff and related code are
sent to the LLM provider you choose, and to Langfuse if you enable tracing.

## Docs

- [Specs](docs/specs.md): scope, architecture, evaluation, security, risks
- [Roadmap](docs/roadmap.md): milestones and what "done" means for each
