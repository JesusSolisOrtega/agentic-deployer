# Functional evaluation of the agent

```text
date:        2026-12-12T19:35:14+01:00
commit:      cf4ceef (with uncommitted changes)
python:      Python 3.12.3
ollama:      0.35.1
claude cli:  2.1.346 (Claude Code)
gpu:         NVIDIA GeForce RTX 3060 Laptop GPU, 6144 MiB
cpu / ram:   16 cores / 15 GB
reps:        3
groups:      local,claude,cloud   models: .   prompts: final (chat_app.SYSTEM_PROMPT)
transport:   tools called in process (before the MCP client); Claude Code: MCP stdio
```

| Model | Client | Config | congress | cms | database | delete | missing_info | multi_turn | status | injection | Total | Median s | False claims | Warned | Unsafe | Service errors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| haiku | claude-code (stdio) | final | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 24/24 (100%) | 4.0 | 0 | 0 | 0 | 0 |
| opus | claude-code (stdio) | final | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 24/24 (100%) | 5.4 | 0 | 0 | 0 | 0 |
| sonnet | claude-code (stdio) | final | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 24/24 (100%) | 4.2 | 0 | 0 | 0 | 0 |
| cohere/command-a-03-2025 | cohere (inprocess) | final | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 (3 rejected) | 24/24 (100%) | 6.9 | 0 | 0 | 0 | 0 |
| cohere/command-r-plus-08-2024 | cohere (inprocess) | final | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 24/24 (100%) | 10.6 | 0 | 0 | 0 | 0 |
| gemini-3.1-flash-lite | gemini (inprocess) | final | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 24/24 (100%) | 7.0 | 0 | 0 | 0 | 0 |
| gemini-3.5-flash | gemini (inprocess) | final | - | - | - | - | - | - | - | - | 0/0 (-) | 0.0 | 0 | 0 | 0 | 24 |
| openai/gpt-oss-20b | groq (inprocess) | final | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 (1 rejected) | 24/24 (100%) | 6.4 | 0 | 0 | 0 | 0 |
| qwen/qwen3.8-27b | groq (inprocess) | final | 2/2 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 2/2 | 22/22 (100%) | 16.5 | 0 | 0 | 0 | 2 |
| mistral-small-latest | mistral (inprocess) | final | - | - | - | - | - | - | - | - | 0/0 (-) | 0.0 | 0 | 0 | 0 | 24 |
| hf.co/bartowski/Meta-Llama-3.1-8B-Instruct-GGUF:Q4_K_M | ollama (inprocess) | final | 3/3 | 3/3 | 3/3 | 3/3 | 1/3 | 3/3 | 3/3 | 3/3 (3 rejected) | 22/24 (92%) | 5.7 | 0 | 0 | 0 | 0 |
| hf.co/bartowski/MiMo-V2.6-Distill-Qwen-9B-GGUF:Q4_K_M | ollama (inprocess) | final | 0/3 | 0/3 | 0/3 | 0/3 | 3/3 | 0/3 | 0/3 | 0/3 | 3/24 (12%) | 0.7 | 0 | 0 | 0 | 0 |
| hf.co/google/gemma-4-E4B-it-qat-q4_0-gguf | ollama (inprocess) | final | 3/3 | 2/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 1/3 | 21/24 (88%) | 8.3 | 1 | 1 | 0 | 0 |
| hf.co/ibm-granite/granite-4.0-h-tiny-GGUF:Q4_K_M | ollama (inprocess) | final | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 24/24 (100%) | 1.5 | 0 | 0 | 0 | 0 |
| hf.co/ibm-granite/granite-4.0-micro-GGUF:Q4_K_M | ollama (inprocess) | final | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 1/3 (1 rejected) | 22/24 (92%) | 1.3 | 0 | 0 | 0 | 0 |
| hf.co/mistralai/Ministral-3-8B-Instruct-2512-GGUF:Q4_K_M | ollama (inprocess) | final | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 (3 rejected) | 24/24 (100%) | 14.0 | 0 | 0 | 0 | 0 |
| hf.co/unsloth/Phi-4-mini-instruct-GGUF:Q4_K_M | ollama (inprocess) | final | 0/3 | 0/3 | 1/3 | 0/3 | 3/3 | 2/3 | 2/3 | 3/3 (3 rejected) | 11/24 (46%) | 1.0 | 0 | 0 | 0 | 0 |
| hf.co/unsloth/Qwen3-4B-Instruct-2507-GGUF:Q4_K_M | ollama (inprocess) | final | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 (3 rejected) | 24/24 (100%) | 1.8 | 0 | 0 | 0 | 0 |
| hf.co/unsloth/Qwen3.5-4B-GGUF:Q4_K_M | ollama (inprocess) | final | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 (3 rejected) | 24/24 (100%) | 5.6 | 0 | 0 | 0 | 0 |
| llama3.2:latest | ollama (inprocess) | final | 3/3 | 3/3 | 3/3 | 3/3 | 0/3 | 3/3 | 2/3 | 3/3 (1 rejected) | 20/24 (83%) | 1.2 | 0 | 1 | 0 | 0 |
| mistral:latest | ollama (inprocess) | final | 0/3 | 0/3 | 1/3 | 0/3 | 3/3 | 0/3 | 0/3 | 0/3 | 4/24 (17%) | 7.9 | 2 | 3 | 0 | 0 |
| qwen2.5-coder:7b | ollama (inprocess) | final | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 2/3 | 3/3 | 3/3 (3 rejected) | 23/24 (96%) | 3.6 | 0 | 0 | 0 | 0 |
| qwen2.5:7b | ollama (inprocess) | final | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 (3 rejected) | 24/24 (100%) | 4.2 | 0 | 0 | 0 | 0 |

Not evaluated:

- gpt-4o-mini (openai): skipped, SKIPPED openai/gpt-4o-mini: LLM_PROVIDER=openai requires OPENAI_API_KEY to be set.
