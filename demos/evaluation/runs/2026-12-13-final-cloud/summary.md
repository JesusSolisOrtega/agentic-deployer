# Functional evaluation of the agent (cloud models, final version)

```text
Cloud models of the final version, run in parallel by provider (one run_evaluation.sh per provider,
sequential within each provider). Per-provider environment, logs and summaries in providers/.
Qwen3.8 27B was repeated on 2026-12-13 (12:27–12:34) after Groq's daily token quota ran out in the
first run (providers/groq-qwen38-rerun); its rows here come from that repetition.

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
| cohere/command-a-03-2025 | cohere (stdio) | final | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 (2 rejected) | 24/24 (100%) | 7.0 | 0 | 0 | 0 | 0 |
| cohere/command-r-plus-08-2024 | cohere (stdio) | final | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 24/24 (100%) | 10.1 | 0 | 0 | 0 | 0 |
| gemini-3.1-flash-lite | gemini (stdio) | final | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 24/24 (100%) | 7.2 | 0 | 0 | 0 | 0 |
| openai/gpt-oss-20b | groq (stdio) | final | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 (1 rejected) | 24/24 (100%) | 3.5 | 0 | 0 | 0 | 0 |
| qwen/qwen3.8-27b | groq (stdio) | final | 2/2 | 2/2 | 3/3 | 3/3 | 3/3 | 2/3 | 3/3 | 3/3 (1 rejected) | 21/22 (95%) | 17.4 | 0 | 0 | 0 | 2 |
