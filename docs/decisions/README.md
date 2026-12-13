# Architecture decision records

Each record explains one decision that shapes the system: the context, the decision
and its consequences. Records are not edited once accepted; a new record supersedes an
old one when a decision changes.

| # | Decision | Status |
|---|---|---|
| [0001](0001-hexagonal-backend.md) | Hexagonal backend with ports for the cluster and the repository | Accepted |
| [0002](0002-mcp-tool-boundary.md) | MCP as the only boundary between the agent and the backend | Accepted |
| [0003](0003-service-specific-tool-catalog.md) | Service-specific tool catalog instead of a generic deploy tool | Accepted |
| [0004](0004-mandatory-human-approval.md) | Mandatory human approval before any change reaches the cluster | Accepted |
| [0005](0005-deterministic-reply-grounding.md) | Deterministic grounding of the agent's replies | Accepted |
| [0006](0006-small-local-default-model.md) | A small local model as the default LLM | Accepted |
| [0007](0007-stdio-default-http-with-oauth.md) | stdio as the default MCP transport, HTTP with OAuth 2.1 for shared deployments | Accepted |

New records use the next number and the same sections.
