# Agentic Deployer

<p align="center">
  <b>English</b> | <b><a href="README.es.md">Español</a></b>
</p>
<p align="center">
  <a href="https://github.com/JesusSolisOrtega/agentic-deployer/actions/workflows/ci.yml"><img src="https://github.com/JesusSolisOrtega/agentic-deployer/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI" /></a>
  <img src="https://img.shields.io/badge/python-3.12-blue" alt="Python 3.12" />
  <img src="https://img.shields.io/badge/license-AGPL--3.0-green" alt="AGPL-3.0" />
  <a href="https://github.com/JesusSolisOrtega/agentic-deployer/releases/tag/v1.0.0"><img src="https://img.shields.io/github/v/release/JesusSolisOrtega/agentic-deployer" alt="Release" /></a>
</p>

An internal developer platform where researchers ask for infrastructure in plain
language and an LLM agent turns the request into a deployment that an IT operator
approves before anything reaches the cluster.

The agent never touches the cluster or its credentials. It reaches the platform only
through a narrow [Model Context Protocol](https://modelcontextprotocol.io) tool catalog;
deterministic code validates every request, and a human approves it.

<p align="center">
  <img src="docs/img/chat_hitl_notification.png" alt="Chat with the request tracking panel" width="49%" />
  <img src="docs/img/dashboard_hitl.png" alt="HITL operations dashboard" width="49%" />
</p>

## Features

- **Conversational requests.** A Streamlit chat with a ReAct agent that asks for missing
  data, tracks the user's requests and notifies when they are approved or rejected.
- **MCP tool catalog.** Service-specific tools (congress website, department CMS, Python
  app, static site, database, decommission, status). Image, port and resources are fixed
  by the tool, so an injected image or privileged port cannot be expressed.
- **Deterministic security validator.** DNS-1123 names, unprivileged ports, pinned images
  from trusted registries, CPU and memory quotas, no secrets in environment variables.
- **Human in the loop.** Every request waits as `PENDING_APPROVAL` until an operator
  approves or rejects it in the dashboard.
- **Grounded replies.** The chat flags any reply that claims a registration or quotes a
  request ID no tool returned.
- **Any LLM, local first.** Ollama by default (IBM Granite 4.0 H-Tiny), or OpenAI, Gemini,
  Groq, Mistral and Cohere. Claude Code and other MCP clients use the same server.
- **Production transport.** MCP over stdio by default, or Streamable HTTP as an OAuth 2.1
  resource server (JWT validation, RFC 9728 metadata).

## Quick start

Requires Python 3.12 or later.

```bash
./scripts/install.sh                                   # venv, dependencies, Chromium, .env
source .venv/bin/activate

uvicorn app.infrastructure.main:app --port 8000        # backend + dashboard
streamlit run app/agent_layer/chat_app.py              # chat (deterministic demo engine)
```

Open the chat at <http://localhost:8501>, ask for "the website of the AI congress, 300
attendees", then approve the request in the dashboard at <http://localhost:8000>.

With a local model:

```bash
ollama pull hf.co/ibm-granite/granite-4.0-h-tiny-GGUF:Q4_K_M
LLM_PROVIDER=ollama streamlit run app/agent_layer/chat_app.py
```

Cloud providers, MCP transports and authorization are described in
[Configuration](docs/configuration.md).

## How it works

```mermaid
flowchart LR
  U((Researcher)) --> UI["Chat<br>ReAct agent"]
  UI <--> LLM[LLM]
  UI <-->|MCP| MCP["MCP server<br>tool catalog"]
  MCP -->|intent| CORE["Backend<br>validator + state machine"]
  T((Operator)) --> DASH["HITL dashboard"] --> CORE
  CORE -->|on approval| K8S[(Cluster)]
```

1. The agent picks a tool and fills a few business fields; the MCP server normalizes them
   and sends an intent to the backend.
2. The backend validates it and stores it as `PENDING_APPROVAL`, or returns an error the
   agent can act on.
3. An operator reviews the generated manifest and approves or rejects it.
4. The researcher follows the state from the chat.

Details in [Architecture](docs/architecture.md) and the
[design decisions](docs/decisions/README.md).

## Evaluation

24 local and cloud models were evaluated end to end: 8 researcher conversations (including
a prompt injection), 3 repetitions each, scored automatically against the real backend.

- 15 models got all 24 conversations right, among them 8 local ones.
- No model registered an unsafe image in 2,160 scored conversations.
- The default local model, Granite 4.0 H-Tiny, scored 24/24 in every run with a 1.5 s
  median per conversation on a 6 GB laptop GPU.
- Metamorphic testing with 21 models found four defects in the tool contract, all fixed;
  six models are invariant inside the system, none in isolation.

Method, full results and how to reproduce them: [Evaluation](docs/evaluation.md).

## Project status

The platform is a working prototype. The cluster is simulated (`FakeK8sAdapter` writes
the Deployment, Service and Ingress manifests to disk) and only the MCP server is
authenticated.

## Roadmap

- Kubernetes/OpenShift adapter and a GitOps alternative (Argo CD, Flux).
- Authentication and roles for the backend and the dashboard, with the user's identity
  carried from the chat to the audit trail.
- PostgreSQL repository and several workers.
- Editing a request in the dashboard before approving it.
- Recording and alerting on suspicious requests.
- Policy as code (OPA or Kyverno) for the validator rules.

## Documentation

| | |
|---|---|
| [Architecture](docs/architecture.md) | Components, lifecycle, security layers, API |
| [Design decisions](docs/decisions/README.md) | Architecture decision records |
| [Configuration](docs/configuration.md) | Providers, models, MCP transports, OAuth |
| [Evaluation](docs/evaluation.md) | Method, results, reproduction |
| [Development](docs/development.md) | Tests, quality gates, CI, releases |
| [Extending](docs/extending.md) | Real cluster, policies, new tools, persistence |
| [Changelog](CHANGELOG.md) | Changes by version |

## Origin

Version [1.0.0](https://github.com/JesusSolisOrtega/agentic-deployer/releases/tag/v1.0.0)
accompanies the author's Master's thesis in Software Engineering at the University of
Seville. Its source tree contains the thesis in Spanish and English (`memoria/`, licensed
under CC BY-NC-SA 4.0) and freezes the code, data and environment behind its results.
The originally submitted version is tagged
[`tfm-submission`](https://github.com/JesusSolisOrtega/agentic-deployer/tree/tfm-submission).
Development continues here as a personal project. To cite it, use
[`CITATION.cff`](CITATION.cff).

## License

Copyright (C) 2026 Jesús Solís Ortega.

The software is distributed under the
[GNU Affero General Public License v3.0](LICENSE). Organizations that want to use it
without the AGPL obligations, or need help integrating it, can contact the author at
[jesussolisortega@gmail.com](mailto:jesussolisortega@gmail.com).
