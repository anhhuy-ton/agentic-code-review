# Specs

Status: draft, nothing implemented yet.

## 1. Problem

Many bugs in a pull request are not visible in the diff. A function starts
returning `nil` in a new case, and the caller that breaks is in another file.
A reviewer model that sees only the diff misses these. Plain RAG helps only when
the affected code happens to look similar to the changed code.

## 2. Hypothesis

> Given the same context token budget, expanding from the changed symbols
> through a code graph, combined with hybrid retrieval, detects more bugs than
> vector-only RAG.

The project is built so that this can be tested and found false.

## 3. Scope

### In scope for v1

- Swift repositories, starting with `home-assistant/iOS`
- Bugs and logic errors: optionals, error handling, edge cases, and changes
  that break callers in other files
- Line comments on pull requests in a fork
- An MCP server that shares the retrieval layer
- A reproducible comparison of retrieval strategies

### Out of scope for v1

- Style, architecture and security review
- Languages other than Swift
- A web chat interface
- Fine-tuning
- Writing or applying fixes
- Private repositories

## 4. Architecture

```mermaid
flowchart LR
    Repo[Swift repo] --> Parse[Parse and chunk by symbol]
    Parse --> Qdrant[(Qdrant: dense + BM25)]
    Parse --> Graph[(Code graph)]
    PR[Pull request diff] --> Review[Review pipeline]
    Qdrant --> Retrieval[Retrieval]
    Graph --> Retrieval
    Retrieval --> Review
    Review --> Comments[PR comments]
    Retrieval --> MCP[MCP server]
    Review --> MCP
```

### 4.1 Indexing

- Parse with tree-sitter and chunk by symbol (function, initializer, property,
  type), not by a fixed number of lines.
- Store for each chunk: path, line range, symbol name, kind, enclosing type,
  signature, doc comment and commit SHA.
- Split symbols that exceed the embedding model's input limit, and keep the
  signature on every part.
- Tie every index to one commit. Re-index only files whose content changed.

### 4.2 Code graph

- Nodes: files, types, functions and properties.
- Edges: `contains`, `calls`, `conforms_to`, `inherits`, `extends`,
  `references_type`.
- tree-sitter gives syntax, not types, so call edges are resolved by name and
  are approximate. Ambiguous edges are kept and marked with a confidence level.
- If this proves too inaccurate, evaluate the Swift compiler's index data as
  the source of edges.

### 4.3 Retrieval

1. Map changed lines to changed symbols.
2. Expand through the graph to callers, conformances and overrides.
3. Run hybrid search (dense + BM25) and fuse the rankings.
4. Rerank the combined candidates.
5. Fill a fixed token budget.

Each step can be switched off by configuration, because the experiment depends
on it.

### 4.4 Review pipeline (LangGraph)

`load diff -> find changed symbols -> retrieve -> review -> verify -> publish`

- **Review** returns structured findings: file, line, explanation, severity and
  the retrieved code that supports the claim.
- **Verify** checks each finding against its evidence and drops unsupported ones.
- **Publish** comments only on lines that are part of the diff, as GitHub
  requires. A problem in an unchanged caller is reported on the changed line
  that causes it.
- A dry-run mode prints findings without posting, and is the default.

### 4.5 Interfaces

| Interface | Purpose |
| --- | --- |
| CLI | `index`, `search`, `review`, `eval` |
| FastAPI | Receives pull request events and runs reviews |
| MCP server | `search_code`, `find_references`, `review_diff` |

### 4.6 Models

- LLM access goes through one provider interface. Use a free tier first, and a
  low-cost paid provider when rate limits block the evaluation.
- Embeddings and reranking run locally where quality allows.
- LLM responses are cached by model, prompt and parameters, so experiments can
  be repeated without paying again.

## 5. Experiment design

### 5.1 Dataset

Source: merged bug-fix pull requests in `home-assistant/iOS`. On 2026-12-15 the
repository had 3,336 Swift files and 3,446 merged pull requests, 595 of them
with "fix" in the title.

1. Filter candidates by hand. Many "fix" pull requests only change UI, CI or
   dependencies. Target: 50 to 100 logic bugs.
2. Reverse each fix to create a pull request that introduces a known bug at a
   known location.
3. Label each case with the location, the explanation, and whether finding the
   bug requires code outside the diff.
4. Split into a development set for tuning and a held-out test set that is used
   only for final results.

Some clean pull requests are included to measure false positives.

### 5.2 Variants

| ID | Retrieval |
| --- | --- |
| A | None, diff only |
| B | Dense vectors |
| C | Dense + BM25 |
| D | C + reranker |
| E | D + code graph |

All variants use the same LLM and prompt. B to E also share the same token
budget.

### 5.3 Metrics

- **Bug detection rate:** share of known bugs found at the right location with
  a correct explanation
- **False comments** per pull request
- **Retrieval recall@k** against the code labelled as necessary
- **Cost and latency** per review

Ragas is a secondary signal for context quality. It is designed for question
answering, so it does not replace bug detection metrics. Whether an explanation
is correct is judged by an LLM, with a sample checked by hand.

### 5.4 Threats to validity

- **Reversed diffs leak hints.** The removed lines show the correct code, which
  makes bugs easier to spot than in real pull requests. Every variant sees the
  same diff, so comparisons remain fair, but absolute detection rates will be
  optimistic. Where possible, add a subset of real pull requests that introduced
  the bug, traced from the fix with `git blame`.
- **Index leakage.** Index the commit just before the fix, so that retrieval
  cannot return the corrected code.
- **Metadata leakage.** Hide the fix's title, description and tests.
- **Training data contamination.** The model may have seen the repository.
  Prefer recent pull requests and report merge dates.
- **One repository.** Results may not transfer to other codebases.

## 6. Security

- Pull request content is untrusted input and may contain prompt injection. The
  review step has no tools that write, and the bot can only post comments.
- The GitHub token gets the minimum permissions needed, on the fork only.
- Code from a pull request is parsed, never executed.
- Secrets come from environment variables and are never committed.
- Only public code is sent to LLM providers.

## 7. Risks

| Risk | Response |
| --- | --- |
| Graph edges are too inaccurate | Measure on a hand-checked sample, then try compiler index data |
| Free tier limits slow the evaluation | Cache responses, then use a low-cost provider |
| Too few usable logic bugs | Widen the search beyond "fix" in the title, or add a second Swift repository |
| Graph retrieval does not help | Report it, and analyse which kinds of bug it helps or hurts |

## 8. Open questions

- Which embedding model and reranker work best for Swift and run locally?
- Which LLM provider is the default?
- Where should the graph be stored: in memory, SQLite, or a graph database?
- Should reviews start from a GitHub App webhook or a GitHub Action?
- Where should the demo be hosted?
