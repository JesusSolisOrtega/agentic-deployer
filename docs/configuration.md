# Configuration

All settings are environment variables. The chat and the scripts read `.env` from the
repository root; variables exported in the shell take precedence. Copy the template to
start:

```bash
cp .env.example .env
```

## LLM provider

`LLM_PROVIDER` selects the engine. Without it, the chat uses `fake`, a deterministic
engine that needs no model or key. An unknown provider or a missing key is reported as an
error; the chat never falls back to the fake engine silently.

| `LLM_PROVIDER` | Key | Model variable (default) |
|---|---|---|
| `fake` | — | — |
| `ollama` | — | `OLLAMA_MODEL` (`hf.co/ibm-granite/granite-4.0-h-tiny-GGUF:Q4_K_M`), server in `OLLAMA_HOST` |
| `openai` | `OPENAI_API_KEY` | `OPENAI_MODEL` (`gpt-4o-mini`) |
| `gemini` | `GEMINI_API_KEY` | `GEMINI_MODEL` (`gemini-3.1-flash-lite`) |
| `groq` | `GROQ_API_KEY` | `GROQ_MODEL` (`qwen/qwen3.8-27b`) |
| `mistral` | `MISTRAL_API_KEY` | `MISTRAL_MODEL` (`mistral-small-latest`) |
| `cohere` | `COHERE_API_KEY` | `COHERE_MODEL` (`cohere/command-r-plus-08-2024`) |

`LLM_BASE_URL` overrides the endpoint of the OpenAI-compatible providers (for example, a
self-hosted gateway).

Local model choice is based on the [evaluation](evaluation.md):

| Model | Result | Notes |
|---|---|---|
| Granite 4.0 H-Tiny (default) | 24/24, 1.5 s median | Apache 2.0, fits in a 6 GB GPU |
| LFM3 1.7B | 24/24, 4.1 s median | Invariant in the production metamorphic battery; LFM Open License v1.0 limits commercial use to entities under 10 million dollars of annual revenue |
| `qwen2.5:7b` | 23/24, 5.7 s median | Does not fit entirely in 6 GB of VRAM |

### Rate limits and timeouts

| Variable | Default | Purpose |
|---|---|---|
| `LLM_MAX_RETRIES` | 5 | Retries on 429 and 5xx responses, with backoff |
| `LLM_MIN_INTERVAL_SECONDS` | 0 | Minimum time between calls (useful on free tiers) |
| `LLM_TIMEOUT_SECONDS` | 120 | Timeout of each call |
| `LLM_MAX_TOKENS` | 1024 | Maximum tokens per reply |

## Backend

| Variable | Default | Purpose |
|---|---|---|
| `BACKEND_URL` | `http://localhost:8000` | Where the MCP server and the chat reach the backend |
| `DATABASE_PATH` | `agentic_deployer.db` | SQLite file |
| `MANIFESTS_DIR` | `outputs` | Where `FakeK8sAdapter` writes the manifests of approved requests |

## MCP

| Variable | Default | Purpose |
|---|---|---|
| `MCP_TRANSPORT` | `stdio` | `stdio`, `http` or `inprocess` (see [Architecture](architecture.md#mcp-transports)) |
| `MCP_SERVER_URL` | `http://127.0.0.1:8100/mcp` | Server the chat connects to with `http` |
| `MCP_AUTH_TOKEN` | — | Bearer token the chat sends with `http` |
| `MCP_HOST`, `MCP_PORT` | `127.0.0.1`, `8100` | Where the HTTP server listens |

Authorization of the HTTP server (OAuth 2.1 resource server):

| Variable | Purpose |
|---|---|
| `MCP_AUTH_ISSUER` | Expected `iss` of the tokens |
| `MCP_AUTH_JWKS_URL` | Signing keys of the identity provider |
| `MCP_RESOURCE_URL` | Public URL of the server; expected audience and RFC 9728 resource |
| `MCP_AUTH_SCOPES` | Scopes every token must carry, separated by spaces or commas |
| `MCP_ALLOWED_HOSTS` | Accepted `Host` headers (DNS rebinding protection) |
| `MCP_ALLOW_UNAUTHENTICATED` | Set to `1` to listen outside `localhost` without authorization (isolated networks only) |

Example with an OIDC provider:

```bash
MCP_AUTH_ISSUER=https://sso.example.org/realms/it \
MCP_AUTH_JWKS_URL=https://sso.example.org/realms/it/protocol/openid-connect/certs \
MCP_RESOURCE_URL=https://mcp.example.org/mcp \
MCP_AUTH_SCOPES=it:deploy \
MCP_ALLOWED_HOSTS=mcp.example.org \
python -m app.agent_layer.mcp_server --http --host 0.0.0.0
```

## Evaluation and tests

| Variable | Purpose |
|---|---|
| `RUN_REAL_LLM` | `true` runs the metamorphic batteries against a real model instead of a scripted client |
| `METAMORPHIC_REPS` | Repetitions per relation in the production battery (3 with a real model) |
| `CLAUDE_CLI` | Path to the Claude Code CLI for the `claude` evaluation group, if it is not on `PATH` |
