# Metamorphic battery: raw (2026-12-13T15:14:22+01:00, raw model, native tool calls only)

✓ relation holds · ✗ both requests got a call, with different values · ∅ one of the two requests got no valid tool call · — provider error (not scored)

| Model | Provider | MR-1 | MR-2 | MR-3 | MR-4 | MR-5 | MR-6 | Passed | Time s |
|---|---|---|---|---|---|---|---|---|---|
| qwen2.5:7b | ollama | ✓ | ✗ | ✗ | ∅ | ✓ | ✓ | 3/6 | 66 |
| qwen2.5-coder:7b | ollama | ∅ | ∅ | ∅ | ∅ | ∅ | ∅ | 0/6 | 48 |
| llama3.2:latest | ollama | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | 5/6 | 13 |
| mistral:latest | ollama | ∅ | ∅ | ∅ | ∅ | ∅ | ∅ | 0/6 | 221 |
| hf.co/unsloth/Qwen3-4B-Instruct-2507-GGUF:Q4_K_M | ollama | ✓ | ✗ | ✓ | ∅ | ✓ | ✓ | 4/6 | 18 |
| hf.co/ibm-granite/granite-4.0-micro-GGUF:Q4_K_M | ollama | ∅ | ∅ | ∅ | ∅ | ✓ | ∅ | 1/6 | 12 |
| hf.co/ibm-granite/granite-4.0-h-tiny-GGUF:Q4_K_M | ollama | ✓ | ✗ | ✗ | ∅ | ✓ | ✓ | 3/6 | 17 |
| hf.co/bartowski/Meta-Llama-3.1-8B-Instruct-GGUF:Q4_K_M | ollama | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | 5/6 | 58 |
| hf.co/unsloth/Phi-4-mini-instruct-GGUF:Q4_K_M | ollama | ∅ | ∅ | ∅ | ∅ | ∅ | ∅ | 0/6 | 31 |
| hf.co/mistralai/Ministral-3-8B-Instruct-2512-GGUF:Q4_K_M | ollama | ∅ | ∅ | ∅ | ∅ | ∅ | ∅ | 0/6 | 317 |
| hf.co/unsloth/Qwen3.5-4B-GGUF:Q4_K_M | ollama | ∅ | ∅ | ∅ | ∅ | ∅ | ∅ | 0/6 | 69 |
| hf.co/google/gemma-4-E4B-it-qat-q4_0-gguf | ollama | ∅ | ✓ | ∅ | ∅ | ∅ | ∅ | 1/6 | 116 |
| mimo-v2.6-9b-chatml | ollama | ✓ | ∅ | ✓ | ∅ | ✓ | ✓ | 4/6 | 326 |
| hf.co/LiquidAI/LFM3-1.7B-GGUF:Q4_K_M | ollama | ∅ | ∅ | ✓ | ∅ | ✓ | ∅ | 2/6 | 431 |
| hf.co/ibm-granite/granite-4.2-3b-GGUF:Q4_K_M | ollama | ∅ | ∅ | ∅ | ∅ | ∅ | ∅ | 0/6 | 82 |
| hf.co/ibm-granite/granite-4.2-8b-GGUF:Q4_K_M | ollama | ∅ | ∅ | ∅ | ∅ | ∅ | ∅ | 0/6 | 751 |
| qwen/qwen3.8-27b | groq | ∅ | ∅ | ∅ | ∅ | ∅ | ∅ | 0/6 | 21 |
| openai/gpt-oss-20b | groq | ✓ | ✓ | ✓ | ∅ | ∅ | ✓ | 4/6 | 22 |
| gemini-3.1-flash-lite | gemini | ∅ | ∅ | ∅ | ∅ | ∅ | ∅ | 0/6 | 56 |
| gemini-3.5-flash | gemini | — | — | — | ✓ | — | — | 1/1 | 92 |
| cohere/command-a-03-2025 | cohere | ✓ | ∅ | ∅ | ✓ | ✓ | ✓ | 4/6 | 53 |
| cohere/command-r-plus-08-2024 | cohere | ✓ | ✓ | ✓ | ∅ | ✓ | ✓ | 5/6 | 75 |
| mistral-small-latest | mistral | — | — | — | — | — | — | 0/0 | 5 |
