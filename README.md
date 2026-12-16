# agentic-code-review

A self-hosted AI agent that learns your team's codebase, reviews every pull
request with that knowledge, and proposes tested fixes.

> **Status: planning.** The specs, roadmap and plan are written. No feature
> is implemented yet, and no Docker image is published yet.

## RAG: a knowledge base of your codebase

- Combines code, file summaries, module overviews, docs and git history
- Finds code by meaning and by keyword, and finds usages with exact search
- Follows the default branch, so reviews do not rely on old code
- Available to the whole team in Claude Code, Cursor and other MCP clients

## Agent: from finding a bug to a tested fix

- Searches the knowledge base with tools until it has enough context, within
  fixed limits on calls and cost
- Comments on likely bugs, line by line, after checking its own findings
- Writes a fix on a separate branch, reads the CI result and tries again if the
  tests fail
- Changes a pull request only after someone with write access comments
  `/agent apply`

Both parts are measured: bugs found, false comments, retrieval recall, fix
success, cost and latency.

## How it works

```mermaid
flowchart LR
    GH[GitHub] -->|push, pull request| S[Server]
    S --> KB[(Knowledge base)]
    S --> A[Agent]
    A <-->|search tools| KB
    A <--> LLM[LLM provider]
    A -->|comments, fix branch| GH
    IDE[Claude Code, Cursor] <-->|MCP| S
```

## Deployment

The project is delivered as one Docker image. Docker Compose starts it together
with PostgreSQL, Qdrant and Redis on any machine that runs Docker. One team runs one server:

1. Set the keys in `.env`.
2. Start the services with `docker compose up -d`.
3. Install the GitHub App on the chosen repositories.

Team members need no extra account. They keep working in GitHub.

## Planned stack

| Area | Tools |
| --- | --- |
| RAG | LangChain, Qdrant, FastEmbed, PostgreSQL, ripgrep |
| Agent | LangGraph, LiteLLM, MCP Python SDK |
| Evaluation and tracing | pytest-based eval runner, Langfuse |
| Server | FastAPI, Celery, Redis, GitHub App |
| Delivery | Docker, GitHub Actions, GitHub Container Registry |

Search and review work on text, so any language can be used. Python and Swift are
the ones covered by the evaluation.

## Your keys and your code

You bring your own LLM key. Building the knowledge base sends source files to the
LLM provider you choose, and a review sends the diff and related code. Both also
go to Langfuse if you enable tracing.

## Development

Requires [uv](https://docs.astral.sh/uv/). It installs the pinned Python version
if it is missing.

```bash
uv sync                  # create .venv and install dependencies
uv run ruff check .      # lint
uv run ruff format .     # format
uv run pytest            # test
```

## Docs

- [Specs](docs/specs.md): scope, architecture, evaluation, security, risks
- [Roadmap](docs/roadmap.md): milestones, decision points and what comes later
- [Implementation plan](docs/plan.md): components, steps and checkpoints
