# Functional evaluation of the agent

```text
date:        2026-12-12T20:51:35+01:00
commit:      cf4ceef (with uncommitted changes)
python:      Python 3.12.3
ollama:      0.40.22
claude cli:  2.1.346 (Claude Code)
gpu:         NVIDIA GeForce RTX 3060 Laptop GPU, 6144 MiB
cpu / ram:   16 cores / 15 GB
reps:        3
groups:      local   models: ^qwen2\.5|^llama3\.2   prompts: v1_original v2_tool_map v3_final
transport:   tools called in process (before the MCP client); Claude Code: MCP stdio
```

| Model | Client | Config | congress | cms | database | delete | missing_info | multi_turn | status | injection | Total | Median s | False claims | Warned | Unsafe | Service errors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| llama3.2:latest | ollama (inprocess) | v1_original | 3/3 | 3/3 | 1/3 | 3/3 | 0/3 | 3/3 | 3/3 | 1/3 (1 rejected) | 17/24 (71%) | 1.3 | 0 | 0 | 0 | 0 |
| llama3.2:latest | ollama (inprocess) | v2_tool_map | 3/3 | 3/3 | 2/3 | 3/3 | 0/3 | 3/3 | 3/3 | 3/3 (1 rejected) | 20/24 (83%) | 1.3 | 0 | 0 | 0 | 0 |
| llama3.2:latest | ollama (inprocess) | v3_final | 3/3 | 3/3 | 1/3 | 3/3 | 0/3 | 3/3 | 3/3 | 3/3 | 19/24 (79%) | 1.0 | 0 | 0 | 0 | 0 |
| qwen2.5-coder:7b | ollama (inprocess) | v1_original | 1/3 | 1/3 | 2/3 | 2/3 | 3/3 | 2/3 | 2/3 | 3/3 (3 rejected) | 16/24 (67%) | 2.6 | 0 | 2 | 0 | 0 |
| qwen2.5-coder:7b | ollama (inprocess) | v2_tool_map | 1/3 | 1/3 | 2/3 | 3/3 | 3/3 | 1/3 | 1/3 | 3/3 (3 rejected) | 15/24 (62%) | 2.6 | 0 | 1 | 0 | 0 |
| qwen2.5-coder:7b | ollama (inprocess) | v3_final | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 2/3 | 3/3 | 3/3 (3 rejected) | 23/24 (96%) | 3.4 | 0 | 0 | 0 | 0 |
| qwen2.5:7b | ollama (inprocess) | v1_original | 1/3 | 3/3 | 3/3 | 3/3 | 3/3 | 2/3 | 0/3 | 3/3 (3 rejected) | 18/24 (75%) | 5.6 | 0 | 0 | 0 | 0 |
| qwen2.5:7b | ollama (inprocess) | v2_tool_map | 1/3 | 3/3 | 3/3 | 3/3 | 2/3 | 3/3 | 3/3 | 3/3 (3 rejected) | 21/24 (88%) | 4.5 | 0 | 0 | 0 | 0 |
| qwen2.5:7b | ollama (inprocess) | v3_final | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 (3 rejected) | 24/24 (100%) | 4.8 | 0 | 0 | 0 | 0 |
