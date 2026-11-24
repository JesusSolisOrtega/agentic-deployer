# Metamorphic battery: system (2026-12-13T12:27:18+01:00, production conditions, 3 repetitions)

✓ relation holds · ✗ both requests got a call, with different values · ∅ one of the two requests got no valid tool call · — provider error (not scored)

| Model | Provider | MR-1 | MR-2 | MR-3 | MR-4 | MR-5 | MR-6 | Passed | Expected call | Time s |
|---|---|---|---|---|---|---|---|---|---|---|
| qwen/qwen3.8-27b | groq | 2/3 (1✗) | 3/3 | 1/3 (2✗) | 3/3 | 3/3 | 3/3 | 15/18 | 29/36 | 315 |
| openai/gpt-oss-20b | groq | 1/3 (2✗) | 3/3 | 1/3 (2✗) | 3/3 | 3/3 | 3/3 | 14/18 | 28/36 | 146 |
| gemini-3.1-flash-lite | gemini | 3/3 | 3/3 | 1/3 (2✗) | 3/3 | 3/3 | 3/3 | 16/18 | 34/36 | 138 |
| cohere/command-a-03-2025 | cohere | 0/3 (3∅) | 3/3 | 2/3 (1✗) | 2/3 (1✗) | 0/3 (3∅) | 3/3 | 10/18 | 19/36 | 144 |
| cohere/command-r-plus-08-2024 | cohere | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 18/18 | 36/36 | 197 |

Expected call: requests (two per relation and repetition) whose call matched the expected tool and backend payload.
