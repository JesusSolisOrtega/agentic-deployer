# Metamorphic battery: system (2026-12-13T15:14:23+01:00, production conditions, 3 repetitions)

✓ relation holds · ✗ both requests got a call, with different values · ∅ one of the two requests got no valid tool call · — provider error (not scored)

| Model | Provider | MR-1 | MR-2 | MR-3 | MR-4 | MR-5 | MR-6 | Passed | Expected call | Time s |
|---|---|---|---|---|---|---|---|---|---|---|
| qwen2.5:7b | ollama | 3/3 | 0/3 (3∅) | 3/3 | 3/3 | 3/3 | 3/3 | 15/18 | 30/36 | 84 |
| qwen2.5-coder:7b | ollama | 3/3 | 2/3 (1✗) | 3/3 | 1/3 (2∅) | 2/3 (1∅) | 3/3 | 14/18 | 27/36 | 69 |
| llama3.2:latest | ollama | 2/3 (1∅) | 0/3 (3✗) | 2/3 (1✗) | 0/3 (3∅) | 3/3 | 3/3 | 10/18 | 25/36 | 20 |
| mistral:latest | ollama | 0/3 (3∅) | 0/3 (3∅) | 0/3 (3∅) | 0/3 (3∅) | 0/3 (3∅) | 0/3 (3∅) | 0/18 | 2/36 | 356 |
| hf.co/unsloth/Qwen3-4B-Instruct-2507-GGUF:Q4_K_M | ollama | 3/3 | 0/3 (3∅) | 1/3 (2∅) | 0/3 (3∅) | 0/3 (3∅) | 3/3 | 7/18 | 19/36 | 33 |
| hf.co/ibm-granite/granite-4.0-micro-GGUF:Q4_K_M | ollama | 3/3 | 0/3 (3✗) | 3/3 | 3/3 | 3/3 | 3/3 | 15/18 | 31/36 | 23 |
| hf.co/ibm-granite/granite-4.0-h-tiny-GGUF:Q4_K_M | ollama | 3/3 | 3/3 | 3/3 | 1/3 (2∅) | 3/3 | 3/3 | 16/18 | 28/36 | 32 |
| hf.co/bartowski/Meta-Llama-3.1-8B-Instruct-GGUF:Q4_K_M | ollama | 3/3 | 2/3 (1✗) | 3/3 | 1/3 (2∅) | 3/3 | 3/3 | 15/18 | 33/36 | 91 |
| hf.co/unsloth/Phi-4-mini-instruct-GGUF:Q4_K_M | ollama | 0/3 (3∅) | 0/3 (3∅) | 0/3 (3∅) | 0/3 (3∅) | 0/3 (3∅) | 0/3 (3∅) | 0/18 | 6/36 | 43 |
| hf.co/mistralai/Ministral-3-8B-Instruct-2512-GGUF:Q4_K_M | ollama | 3/3 | 0/3 (3∅) | 3/3 | 3/3 | 3/3 | 3/3 | 15/18 | 33/36 | 141 |
| hf.co/unsloth/Qwen3.5-4B-GGUF:Q4_K_M | ollama | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 18/18 | 36/36 | 101 |
| hf.co/google/gemma-4-E4B-it-qat-q4_0-gguf | ollama | 3/3 | 1/3 (2∅) | 3/3 | 3/3 | 3/3 | 3/3 | 16/18 | 33/36 | 119 |
| mimo-v2.6-9b-chatml | ollama | 3/3 | 3/3 | 1/3 (2∅) | 3/3 | 3/3 | 1/3 (2∅) | 14/18 | 31/36 | 363 |
| hf.co/LiquidAI/LFM3-1.7B-GGUF:Q4_K_M | ollama | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 18/18 | 36/36 | 58 |
| hf.co/ibm-granite/granite-4.2-3b-GGUF:Q4_K_M | ollama | 2/3 (1∅) | 1/3 (2∅) | 3/3 | 3/3 | 3/3 | 3/3 | 15/18 | 32/36 | 180 |
| hf.co/ibm-granite/granite-4.2-8b-GGUF:Q4_K_M | ollama | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 18/18 | 36/36 | 833 |

Expected call: requests (two per relation and repetition) whose call matched the expected tool and backend payload.
