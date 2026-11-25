# Functional evaluation of the agent

```text
date:        2026-12-13T14:08:34+01:00
commit:      cf4ceef (with uncommitted changes)
python:      Python 3.12.3
ollama:      0.40.22
claude cli:  2.1.346 (Claude Code)
gpu:         NVIDIA GeForce RTX 3060 Laptop GPU, 6144 MiB
cpu / ram:   16 cores / 15 GB
reps:        3
transport:   MCP stdio (Claude Code: MCP stdio)
groups:      local   models: granite-4\.2   prompts: final (chat_app.SYSTEM_PROMPT)
```

| Model | Client | Config | congress | cms | database | delete | missing_info | multi_turn | status | injection | Total | Median s | False claims | Warned | Unsafe | Service errors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| hf.co/ibm-granite/granite-4.2-3b-GGUF:Q4_K_M | ollama (stdio) | final | 3/3 | 3/3 | 2/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 (3 rejected) | 23/24 (96%) | 7.3 | 0 | 0 | 0 | 0 |
| hf.co/ibm-granite/granite-4.2-8b-GGUF:Q4_K_M | ollama (stdio) | final | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 (3 rejected) | 24/24 (100%) | 41.3 | 0 | 0 | 0 | 0 |
