# Metamorphic battery: system (2026-12-13T12:27:18+01:00, production conditions, 3 repetitions)

✓ relation holds · ✗ both requests got a call, with different values · ∅ one of the two requests got no valid tool call · — provider error (not scored)

| Model | Provider | MR-1 | MR-2 | MR-3 | MR-4 | MR-5 | MR-6 | Passed | Expected call | Time s |
|---|---|---|---|---|---|---|---|---|---|---|
| qwen2.5:7b | ollama | 2/3 (1✗) | 1/3 (1✗ 1∅) | 3/3 | 0/3 (3✗) | 3/3 | 3/3 | 12/18 | 26/36 | 81 |
| qwen2.5-coder:7b | ollama | 0/3 (3✗) | 2/3 (1∅) | 3/3 | 0/3 (3✗) | 2/3 (1∅) | 3/3 | 10/18 | 23/36 | 83 |
| llama3.2:latest | ollama | 1/3 (1✗ 1∅) | 3/3 | 3/3 | 0/3 (2✗ 1∅) | 2/3 (1∅) | 3/3 | 12/18 | 20/36 | 19 |

Expected call: requests (two per relation and repetition) whose call matched the expected tool and backend payload.
