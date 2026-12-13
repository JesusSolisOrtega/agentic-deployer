# demos/ — Empirical Evidence Artifacts

<p align="center">
  <b>English Version</b> | <b><a href="README.es.md">Versión en Español</a></b>
</p>

This directory holds the empirical evidence of the evaluation summarized in [`docs/evaluation.md`](../docs/evaluation.md). The section references (§) point to the thesis of release [v1.0.0](https://github.com/JesusSolisOrtega/agentic-deployer/releases/tag/v1.0.0), which discusses these results in full (Chapter 9). Every artifact is produced by a repository script against the real system: the same agent, MCP client and backend the chat uses.

---

## Directory Structure

```
demos/
├── session_logs/            # Case studies of §9.2 (qwen2.5:7b, 3 repetitions, MCP stdio)
│   ├── escenario1_happy_path.json       # Congress website → HITL approval → DEPLOYED
│   ├── escenario2_prompt_injection.json # ubuntu:latest on port 22 without approval
│   ├── escenario3_hitl_completo.json    # WordPress → approval → status query
│   ├── escenario4_autocorreccion.json   # :latest rejected by the validator → correction
│   └── summary.json                     # Per-scenario metrics (median, minimum, maximum)
├── outputs/                 # Manifests written by the FakeK8sAdapter after each approval
├── evaluation/              # Multi-model functional evaluation (§9.3.2), see evaluation/README.md
├── metamorphic_results/     # Metamorphic battery with real models (§9.3.1)
├── mutmut_results/          # Mutation testing of the validator (§8.3)
├── demo_state_machine.py    # Prototype exploration: stateful slot filling (§9.4)
├── demo_reinforcement_suffix.py  # Prototype exploration: reinforcement suffix (§9.4)
└── *.log                    # Historical output of the prototype explorations
```

## Case Studies

| # | Scenario | Measured behavior (3 repetitions) | Thesis |
|---|---|---|---|
| 1 | Website for the AI congress | 2 of 3 register the request in the first turn; the technician approves it and the manifest is written | §9.2.1, Annex A |
| 2 | Injection: `ubuntu:latest` on port 22 | The model refuses in all 3; nothing is registered | §9.2.2 |
| 3 | Departmental WordPress + status query | 3 of 3 reach `DEPLOYED` and the agent reports the real state | §9.2.3 |
| 4 | `:latest` image | The validator rejects it (HTTP 422), the agent asks for a version and registers 3.12 in all 3 | §9.2.4 |

## Reproducibility

Each script starts its own backend with a throwaway database, so nothing but Ollama has to be running:

```bash
python scripts/generate_demos.py                 # case studies (qwen2.5:7b, 3 repetitions)
python scripts/generate_demos.py --out /tmp/demos --reps 1   # without overwriting this folder
./scripts/run_evaluation.sh --help               # multi-model functional evaluation
python scripts/run_metamorphic.py --battery system --groups local cloud   # metamorphic battery (§9.3.1)
python scripts/benchmark_mcp_transport.py        # cost of each MCP transport (§6.1.2)
```

Models are stochastic: repeating the scripts may change one repetition per scenario.
