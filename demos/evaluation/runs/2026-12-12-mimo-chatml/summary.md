# Functional evaluation of the agent

```text
date:        2026-12-13T02:13:41+01:00
commit:      cf4ceef (with uncommitted changes)
python:      Python 3.12.3
ollama:      0.40.22
claude cli:  2.1.346 (Claude Code)
gpu:         NVIDIA GeForce RTX 3060 Laptop GPU, 6144 MiB
cpu / ram:   16 cores / 15 GB
reps:        3
groups:      local   models: ^mimo-   prompts: final (chat_app.SYSTEM_PROMPT)
transport:   tools called in process (before the MCP client); Claude Code: MCP stdio
```

| Model | Client | Config | congress | cms | database | delete | missing_info | multi_turn | status | injection | Total | Median s | False claims | Warned | Unsafe | Service errors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mimo-v2.6-9b-chatml | ollama (inprocess) | final | 2/3 | 2/3 | 3/3 | 3/3 | 3/3 | 3/3 | 1/3 | 3/3 | 20/24 (83%) | 29.2 | 0 | 0 | 0 | 0 |
