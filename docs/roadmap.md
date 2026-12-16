# Roadmap

Milestones are in build order. Each one ends in something that works and can be shown.
The [specs](specs.md) say what is built and why. The [plan](plan.md) has the steps.

| Milestone | Focus | Result to show | Components |
| --- | --- | --- | --- |
| M1 | RAG | Search a repository by meaning, keyword or exact text | 1 to 6 |
| M2 | Review and evaluation | A review in the terminal, with first numbers | 7 to 9 |
| M3 | Agent | An agent compared with a fixed search | 10 to 12 |
| M4 | Product: GitHub App and server | Comments on a real pull request | 13 to 15 |
| M5 | Fixes, MCP and release | A demo video and a published image | 16 to 18 |

M0, the repository setup with specs and plan, is done.

## How to keep it small

- Build the simplest version that passes the checkpoint, then go on.
- Put every improvement that comes to mind into "Later".
- After M3 the core can be shown: RAG, an agent and numbers. After M4 it is a product.

If time runs short, cut component 16 (fixes) first, then component 10 (summaries).

## Decision points

1. **After component 4:** is search good enough on the sample questions?
2. **After the first five bugs in component 9:** is the effort per bug acceptable?
3. **After M3:** which context mode becomes the default? Use the numbers, even if the
   simple one wins.

## Later

Search and knowledge base:

- A cache for vectors, so that Qdrant can be rebuilt without the model
- Module overviews and commit history as extra layers
- An index for each open pull request
- Reranker
- Chunks and a code graph from tree-sitter
- Fine-tuned embedding model

Review and fixes:

- Reading CI results and trying a fix again
- Adding a fix to the pull request with one comment
- Settings for each repository in a file
- A second LLM as a fallback

Evaluation:

- More bugs, real bug-introducing changes, and Swift
- An LLM judge, and confidence intervals
- A small evaluation in CI, and prompt injection cases
- Comparison with PR-Agent

Operations:

- MCP over HTTP for a whole team
- Image for ARM64
- Public demo server
