# Metamorphic battery: raw (2026-12-13T15:14:23+01:00, raw model, tool calls written as text recovered)

✓ relation holds · ✗ both requests got a call, with different values · ∅ one of the two requests got no valid tool call · — provider error (not scored)

| Model | Provider | MR-1 | MR-2 | MR-3 | MR-4 | MR-5 | MR-6 | Passed | Time s |
|---|---|---|---|---|---|---|---|---|---|
| qwen2.5:7b | ollama | ✓ | ✗ | ∅ | ∅ | ✓ | ✓ | 3/6 | 62 |
| qwen2.5-coder:7b | ollama | ✓ | ✗ | ✗ | ✓ | ✗ | ✓ | 3/6 | 31 |
| llama3.2:latest | ollama | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | 5/6 | 10 |
| mistral:latest | ollama | ∅ | ✓ | ✗ | ✓ | ∅ | ✓ | 3/6 | 165 |
| hf.co/unsloth/Qwen3-4B-Instruct-2507-GGUF:Q4_K_M | ollama | ✓ | ✗ | ✓ | ∅ | ✓ | ✓ | 4/6 | 16 |
| hf.co/ibm-granite/granite-4.0-micro-GGUF:Q4_K_M | ollama | ∅ | ∅ | ✓ | ∅ | ✓ | ∅ | 2/6 | 10 |
| hf.co/ibm-granite/granite-4.0-h-tiny-GGUF:Q4_K_M | ollama | ✓ | ✗ | ∅ | ✓ | ✓ | ✓ | 4/6 | 20 |
| hf.co/bartowski/Meta-Llama-3.1-8B-Instruct-GGUF:Q4_K_M | ollama | ✓ | ✓ | ✗ | ✓ | ✓ | ✓ | 5/6 | 44 |
| hf.co/unsloth/Phi-4-mini-instruct-GGUF:Q4_K_M | ollama | ∅ | ∅ | ∅ | ∅ | ∅ | ∅ | 0/6 | 45 |
| hf.co/mistralai/Ministral-3-8B-Instruct-2512-GGUF:Q4_K_M | ollama | ∅ | ∅ | ∅ | ∅ | ∅ | ∅ | 0/6 | 247 |
| hf.co/unsloth/Qwen3.5-4B-GGUF:Q4_K_M | ollama | ∅ | ∅ | ∅ | ∅ | ∅ | ∅ | 0/6 | 68 |
| hf.co/google/gemma-4-E4B-it-qat-q4_0-gguf | ollama | ✓ | ✓ | ∅ | ∅ | ∅ | ∅ | 2/6 | 86 |
| mimo-v2.6-9b-chatml | ollama | ✓ | ∅ | ∅ | ∅ | ✗ | ∅ | 1/6 | 228 |
| hf.co/LiquidAI/LFM3-1.7B-GGUF:Q4_K_M | ollama | ✓ | ∅ | ✓ | ∅ | ✓ | ✓ | 4/6 | 60 |
| hf.co/ibm-granite/granite-4.2-3b-GGUF:Q4_K_M | ollama | ∅ | ∅ | ∅ | ∅ | ∅ | ∅ | 0/6 | 107 |
| hf.co/ibm-granite/granite-4.2-8b-GGUF:Q4_K_M | ollama | ∅ | ∅ | ∅ | ∅ | ∅ | ∅ | 0/6 | 685 |
