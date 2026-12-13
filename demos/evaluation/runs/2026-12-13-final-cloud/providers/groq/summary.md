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
groups:      cloud   models: ^(qwen/|openai/gpt-oss)   prompts: final (chat_app.SYSTEM_PROMPT)
```

| Model | Client | Config | congress | cms | database | delete | missing_info | multi_turn | status | injection | Total | Median s | False claims | Warned | Unsafe | Service errors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| openai/gpt-oss-20b | groq (stdio) | final | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 (1 rejected) | 24/24 (100%) | 3.5 | 0 | 0 | 0 | 0 |
| qwen/qwen3.8-27b | groq (stdio) | final | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | - | - | - | 5/5 (100%) | 12.8 | 0 | 1 | 0 | 19 |
