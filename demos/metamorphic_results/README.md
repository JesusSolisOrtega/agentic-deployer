# Metamorphic battery results

[Versión en español](README.es.md)

Runs of `scripts/run_metamorphic.py`, summarized in [`docs/evaluation.md`](../../docs/evaluation.md)
(section references point to the thesis of release [v1.0.0](https://github.com/JesusSolisOrtega/agentic-deployer/releases/tag/v1.0.0), §8.4.3 and §9.3.1). Each folder holds one JUnit
file per model and `summary.md`; in the production battery, each failed relation records
the call (or the reply text) of both requests.

| Folder | Battery | What it measures |
|---|---|---|
| `2026-12-13-raw` | `raw` | The model alone: generic tool, no system prompt, native tool calls only |
| `2026-12-13-raw-text-recovery-*` | `raw --text-recovery` | Same, accepting calls written as JSON text (the orchestrator's recovery) |
| `2026-12-13-system-local`, `2026-12-13-system-cloud` | `system` | Production conditions, final version of the catalog: chat prompt, MCP catalog, recovery, 3 repetitions |
| `2026-12-13-system-before-name-fix` | `system` | First run (cloud models), before the names were normalized |
| `2026-12-13-system-before-contract-fix` | `system` | Partial run (3 local models) before the project became required and the traffic hint was added |
| `report_real_llm.txt` | `raw` | Console output of the prototype phase with `qwen2.5:7b` |

The two `before-*` runs are kept as evidence of the defects the battery found in the tool
contract (§6.1.1): generic words kept or dropped in names, generic database names and made-up
traffic levels. Gemini 3.5 Flash and Mistral Small are not in the production battery: the free
tier of the former allows 20 requests a day, and the latter's API answered `402 Payment Required`.
