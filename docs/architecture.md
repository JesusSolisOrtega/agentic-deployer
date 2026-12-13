# Architecture

Agentic Deployer turns a researcher's request in natural language into a deployment
request that an IT operator must approve before anything reaches the cluster. The LLM
only chooses a tool and fills a few business fields; everything that matters for
security is decided by deterministic code.

## Components

```mermaid
flowchart LR
  U((Researcher))
  T((IT operator))
  LLM[LLM provider<br>Ollama or cloud API]
  K8S[(Cluster<br>manifests)]

  subgraph sys [Agentic Deployer]
    UI["Chat<br>Streamlit + ReAct agent"]
    MCP["MCP server<br>tool catalog"]
    CORE["Backend<br>FastAPI + hexagonal domain"]
    DASH["HITL dashboard<br>single-page app"]
  end

  U -->|request| UI
  UI <-->|tool calling| LLM
  UI <-->|MCP: tools/list, tools/call| MCP
  MCP -->|POST /mcp/intent| CORE
  T --> DASH
  DASH -->|/hitl/*| CORE
  CORE -->|YAML on approval| K8S
```

| Component | Code | Role |
|---|---|---|
| Chat | `app/agent_layer/chat_app.py`, `agent.py` | Streamlit UI and ReAct loop (at most 5 tool iterations per turn). Tracks the user's requests and notifies state changes |
| MCP client | `app/agent_layer/mcp_client.py`, `mcp_catalog.py` | Discovers the catalog with `tools/list` and translates it to the provider's function-calling format |
| MCP server | `app/agent_layer/mcp_server.py`, `mcp_auth.py` | Service-specific tools; normalizes names and sends intents to the backend. OAuth 2.1 resource server over HTTP |
| Grounding | `app/agent_layer/grounding.py` | Checks the final reply: no request ID or registration claim unless a tool returned it |
| Backend | `app/infrastructure/main.py` | REST API, HITL endpoints, serves the dashboard |
| Domain | `app/domain/` | `DeploymentIntent`, `DeploymentRecord`, state machine, ports |
| Application | `app/application/` | `SecurityContextValidator` and use cases |
| Adapters | `app/infrastructure/` | SQLite repository and `FakeK8sAdapter`, which writes Deployment + Service + Ingress manifests to disk |
| Dashboard | `app/frontend/index.html` | Pending queue, manifest preview, approve/reject, audit trail |

The backend follows a ports-and-adapters layout: the domain depends on nothing, the
application layer depends on the domain, and adapters implement `DeployPort` and
`DeploymentRepositoryPort`. Replacing the simulated cluster or the database does not
touch the domain (see [Extending](extending.md)).

## Request lifecycle

```mermaid
sequenceDiagram
    participant R as Researcher
    participant C as Chat (ReAct)
    participant L as LLM
    participant M as MCP server
    participant B as Backend
    participant O as Operator

    C->>M: initialize, tools/list
    R->>C: "Website for the AI congress, 300 attendees"
    C->>L: system prompt + tools + message
    L-->>C: tool_call deploy_congress_web{...}
    C->>M: tools/call
    M->>B: POST /mcp/intent
    B-->>M: 201 {deployment_id} (PENDING_APPROVAL)
    M-->>C: tool result
    C->>L: observation
    L-->>C: reply
    C-->>R: grounded reply + tracking panel
    O->>B: POST /hitl/approve/{id}
    B-->>O: DEPLOYED (manifest written)
    C->>B: GET /hitl/status/{id}
    C-->>R: notification
```

Request states:

```mermaid
stateDiagram-v2
    [*] --> PENDING_APPROVAL: intent passes the validator
    PENDING_APPROVAL --> REJECTED: operator rejects
    PENDING_APPROVAL --> APPROVED: operator approves
    APPROVED --> DEPLOYED: adapter succeeds (CREATE)
    APPROVED --> DELETED: adapter succeeds (DELETE)
    APPROVED --> FAILED: adapter error
```

Only `PENDING_APPROVAL` accepts a decision; approving or rejecting twice returns an error.

## Security layers

Each layer works without relying on the previous one:

1. **Tool catalog.** Tools are service-specific (`deploy_congress_web`,
   `deploy_department_cms`, `deploy_python_app`, `deploy_static_website`,
   `deploy_database`, `delete_university_service`, `get_deployment_status`). Image,
   port and resources are fixed by the tool; the model provides the name and one or two
   business facts. A prompt injection cannot ask for an image the catalog cannot express.
2. **Deterministic normalization.** The MCP server turns names into DNS-1123 labels,
   drops generic words ("departamento de", "proyecto") so equivalent requests map to the
   same service, requires the database project and only derives traffic from a stated
   number of attendees.
3. **Security validator** (`app/application/security_validator.py`), applied by the
   backend to every intent: DNS-1123 service name; port ≥ 1024; no `:latest` and no
   untagged images (explicit tag or digest required); trusted registries only; at most
   4 CPU cores and 8 GiB; no secret-like environment variable names; explicit storage for
   databases. Violations return HTTP 422 with a message the agent can act on.
4. **Human approval.** Nothing is applied until an operator approves the request.
5. **Grounding of replies.** A reply that quotes a request ID not returned by a tool, or
   claims a registration the backend did not accept, is flagged to the user.

## MCP transports

| `MCP_TRANSPORT` | Use | Notes |
|---|---|---|
| `stdio` (default) | Development, single node | The chat launches the server as a subprocess; no port is opened |
| `http` | Shared service | Streamable HTTP on port 8100. Requires OAuth 2.1 outside `localhost`: JWT signature (JWKS), issuer, audience, expiry and scope; RFC 9728 metadata on `401` |
| `inprocess` | Tests and evaluation | Direct calls to the catalog functions |

Measured cost per call (`scripts/benchmark_mcp_transport.py`, median): 0.6 ms in
process, 1.3 ms over stdio, 2.2 ms over local HTTP. An LLM turn takes seconds, so the
transport is chosen for topology and security, not speed.

## Backend API

| Method and path | Used by | Purpose |
|---|---|---|
| `POST /mcp/intent` | MCP server | Validate and register an intent (`PENDING_APPROVAL`) |
| `GET /hitl/pending` | Dashboard | Requests waiting for a decision |
| `GET /hitl/stats` | Dashboard | Queue size and today's decisions |
| `POST /hitl/approve/{id}` | Dashboard | Approve and run the adapter |
| `POST /hitl/reject/{id}` | Dashboard | Reject |
| `GET /hitl/status/{id}` | Chat, MCP tool | Researcher-facing status |
| `GET /health` | Operations | Liveness |

Interactive OpenAPI documentation is served at `/docs`.

## Current limitations

- The cluster is simulated: `FakeK8sAdapter` writes manifests to disk instead of calling
  the Kubernetes API.
- Only the MCP server over HTTP is authenticated; the backend and the dashboard are not.
- Operators can approve or reject, but not edit a request before approving it.
- Single process with SQLite; production needs PostgreSQL and several workers.

The [roadmap](../README.md#roadmap) tracks the work on these points.
