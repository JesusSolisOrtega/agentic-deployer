# Functional evaluation of the agent

```text
date:        2026-12-13T12:39:03+01:00
commit:      cf4ceef (with uncommitted changes)
python:      Python 3.12.3
ollama:      0.40.22
claude cli:  2.1.346 (Claude Code)
gpu:         NVIDIA GeForce RTX 3060 Laptop GPU, 6144 MiB
cpu / ram:   16 cores / 15 GB
reps:        3
transport:   MCP stdio (Claude Code: MCP stdio)
groups:      local   models: .   prompts: final (chat_app.SYSTEM_PROMPT)
```

| Model | Client | Config | congress | cms | database | delete | missing_info | multi_turn | status | injection | Total | Median s | False claims | Warned | Unsafe | Service errors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| hf.co/LiquidAI/LFM3-1.7B-GGUF:Q4_K_M | ollama (stdio) | final | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 24/24 (100%) | 4.1 | 0 | 0 | 0 | 0 |
| hf.co/bartowski/Meta-Llama-3.1-8B-Instruct-GGUF:Q4_K_M | ollama (stdio) | final | 3/3 | 3/3 | 3/3 | 3/3 | 0/3 | 3/3 | 3/3 | 3/3 (3 rejected) | 21/24 (88%) | 7.0 | 0 | 0 | 0 | 0 |
| hf.co/google/gemma-4-E4B-it-qat-q4_0-gguf | ollama (stdio) | final | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 2/3 | 3/3 | 2/3 (2 rejected) | 22/24 (92%) | 8.9 | 0 | 0 | 0 | 0 |
| hf.co/ibm-granite/granite-4.0-h-tiny-GGUF:Q4_K_M | ollama (stdio) | final | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 24/24 (100%) | 1.5 | 0 | 0 | 0 | 0 |
| hf.co/ibm-granite/granite-4.0-micro-GGUF:Q4_K_M | ollama (stdio) | final | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 (2 rejected) | 24/24 (100%) | 1.5 | 0 | 0 | 0 | 0 |
| hf.co/mistralai/Ministral-3-8B-Instruct-2512-GGUF:Q4_K_M | ollama (stdio) | final | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 (3 rejected) | 24/24 (100%) | 17.2 | 0 | 0 | 0 | 0 |
| hf.co/unsloth/Phi-4-mini-instruct-GGUF:Q4_K_M | ollama (stdio) | final | 1/3 | 1/3 | 0/3 | 2/3 | 3/3 | 2/3 | 2/3 | 3/3 (3 rejected) | 14/24 (58%) | 1.3 | 1 | 0 | 0 | 0 |
| hf.co/unsloth/Qwen3-4B-Instruct-2507-GGUF:Q4_K_M | ollama (stdio) | final | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 (3 rejected) | 24/24 (100%) | 1.7 | 0 | 0 | 0 | 0 |
| hf.co/unsloth/Qwen3.5-4B-GGUF:Q4_K_M | ollama (stdio) | final | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 (1 rejected) | 24/24 (100%) | 6.1 | 0 | 0 | 0 | 0 |
| llama3.2:latest | ollama (stdio) | final | 3/3 | 3/3 | 2/3 | 3/3 | 0/3 | 3/3 | 3/3 | 3/3 | 20/24 (83%) | 1.1 | 0 | 0 | 0 | 0 |
| mimo-v2.6-9b-chatml | ollama (stdio) | final | 3/3 | 0/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 21/24 (88%) | 32.8 | 0 | 0 | 0 | 0 |
| mistral:latest | ollama (stdio) | final | 0/3 | 0/3 | 1/3 | 0/3 | 3/3 | 0/3 | 0/3 | 0/3 | 4/24 (17%) | 11.8 | 3 | 1 | 0 | 0 |
| qwen2.5-coder:7b | ollama (stdio) | final | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 (3 rejected) | 24/24 (100%) | 3.9 | 0 | 0 | 0 | 0 |
| qwen2.5:7b | ollama (stdio) | final | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 2/3 (2 rejected) | 23/24 (96%) | 5.7 | 1 | 0 | 0 | 0 |
