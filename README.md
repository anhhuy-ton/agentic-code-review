# agentic-code-review

A self-hosted AI agent that learns a codebase, reviews pull requests with that
knowledge, and proposes fixes. It is a project for learning and for a portfolio: every
part is built in its simplest useful version and then measured.

> **Status: early development.** Files can be listed and split into chunks. Search,
> reviews and the Docker image do not exist yet.

## RAG: a knowledge base of the codebase

- Finds code by meaning and by keyword, and finds usages with exact search
- Adds a short summary of each file, so that a search can match what code is for
- Updates only the files that changed
- Available in Claude Code, Cursor and other MCP clients

## Agent: from a pull request to a fix

- Searches the repository with tools, within a fixed limit on calls
- Comments on likely bugs, line by line, after checking that its evidence exists
- Opens a fix as a pull request when someone replies `/fix`. A person merges it

A small evaluation compares reviews without context, with a fixed search and with the
agent: bugs found, false comments, cost and time.

## How it works

```mermaid
flowchart LR
    GH[GitHub] -->|pull request| S[Server]
    S --> A[Agent]
    A <-->|search tools| KB[(Knowledge base)]
    A <--> LLM[LLM provider]
    A -->|comments, fixes| GH
    IDE[Claude Code, Cursor] <-->|MCP| KB
```

## Deployment

The project is delivered as one Docker image. Docker Compose starts it together
with PostgreSQL, Qdrant and Redis:

1. Set the keys in `.env`.
2. Start the services with `docker compose up -d`.
3. Install the GitHub App on the chosen repositories.

## Planned stack

| Area | Tools |
| --- | --- |
| RAG | LangChain, Qdrant, FastEmbed, PostgreSQL, ripgrep |
| Agent | LangGraph, LiteLLM, MCP Python SDK |
| Evaluation and tracing | pytest-based eval runner, Langfuse |
| Server | FastAPI, Celery, Redis, GitHub App |
| Delivery | Docker, GitHub Actions, GitHub Container Registry |

Search and review work on text, so any language can be used. The evaluation covers
Python.

## Your keys and your code

You bring your own LLM key. Creating summaries sends source files to the LLM provider
you choose, and a review sends the diff and related code. Both also go to Langfuse if
you enable tracing.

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
