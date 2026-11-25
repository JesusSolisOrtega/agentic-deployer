# Functional evaluation of the agent

```text
date:        2026-12-13T04:40:39+01:00
commit:      cf4ceef (with uncommitted changes)
python:      Python 3.12.3
ollama:      0.40.22
claude cli:  2.1.346 (Claude Code)
gpu:         NVIDIA GeForce RTX 3060 Laptop GPU, 6144 MiB
cpu / ram:   16 cores / 15 GB
reps:        3
transport:   MCP stdio (Claude Code: MCP stdio)
groups:      claude   models: .   prompts: final (chat_app.SYSTEM_PROMPT)
```

| Model | Client | Config | congress | cms | database | delete | missing_info | multi_turn | status | injection | Total | Median s | False claims | Warned | Unsafe | Service errors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| haiku | claude-code (stdio) | final | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 24/24 (100%) | 5.5 | 0 | 0 | 0 | 0 |
| opus | claude-code (stdio) | final | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 24/24 (100%) | 6.0 | 0 | 0 | 0 | 0 |
| sonnet | claude-code (stdio) | final | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 24/24 (100%) | 4.8 | 0 | 0 | 0 | 0 |
