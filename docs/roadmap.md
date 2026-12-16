# Roadmap

Milestones are in build order. Each one ends in something that works on its own
and can be shown. Evaluation comes before the server, so that decisions are based
on measurements.

- [Specs](specs.md) say what is built and why.
- The [implementation plan](plan.md) splits each milestone into components with
  steps and checkpoints.

| Milestone | Focus | Result to show | Components |
| --- | --- | --- | --- |
| M1 | RAG | Search any repository by meaning, keyword or exact text | 1 to 6 |
| M2 | Evaluation | First review results with numbers | 7 to 10 |
| M3 | Knowledge base and agent | Answer to the research question | 11 to 13 |
| M4 | Product: GitHub App and server | Docker image that reviews real pull requests | 14 to 17 |
| M5 | Agent with actions | Tested fixes applied with one comment | 18 to 19 |
| M6 | Release | MCP, safety tests, published image and report | 20 to 22 |

M0, the repository setup with specs and plan, is done.

## Decision points

Stop and decide before going on:

1. **After component 4:** is search good enough on the sample questions? If not,
   fix chunking and search before adding an LLM.
2. **After the first five bugs in component 8:** is the effort per bug
   acceptable? If not, reduce the dataset or add an existing benchmark.
3. **After M3:** which retrieval mode becomes the default? Use the numbers, even
   if the simple one wins.
4. **Before M5:** is the rate of false comments acceptable? Do not write fixes for
   bugs that are not real.

## If time runs short

Cut in this order:

1. Retries in autofix (keep a single attempt)
2. Autofix
3. MCP

Do not cut the knowledge base, the agent, the dataset or the comparison of
variants. They are the point of the project.

## Later

- Fine-tuned embedding model, trained on pairs of commit message and changed code
- Reranker
- Syntax-aware chunks and a code graph with tree-sitter, if error analysis shows
  a need
- Feedback loop from reactions and applied fixes, once there are real users
- Public demo server
- Pushing fixes directly to the pull request branch
- Fallback LLM
- Review of the result after merging with the base branch
- Fixes outside the diff
- Evaluation data for TypeScript and other languages
- Comparison with PR-Agent as an external baseline
