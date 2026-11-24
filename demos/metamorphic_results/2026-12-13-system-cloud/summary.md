# Metamorphic battery: system (2026-12-13T12:27:18+01:00, production conditions, 3 repetitions)

✓ relation holds · ✗ both requests got a call, with different values · ∅ one of the two requests got no valid tool call · — provider error (not scored)

| Model | Provider | MR-1 | MR-2 | MR-3 | MR-4 | MR-5 | MR-6 | Passed | Expected call | Time s |
|---|---|---|---|---|---|---|---|---|---|---|
| qwen/qwen3.8-27b | groq | 3/3 | 2/3 (1∅) | 3/3 | 2/3 (1∅) | 3/3 | 3/3 | 16/18 | 33/36 | 274 |
| openai/gpt-oss-20b | groq | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 18/18 | 36/36 | 108 |
| gemini-3.1-flash-lite | gemini | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 18/18 | 36/36 | 293 |
| cohere/command-a-03-2025 | cohere | 3/3 | 3/3 | 3/3 | 3/3 | 0/3 (3∅) | 3/3 | 15/18 | 32/36 | 164 |
| cohere/command-r-plus-08-2024 | cohere | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 18/18 | 36/36 | 218 |

Expected call: requests (two per relation and repetition) whose call matched the expected tool and backend payload.
