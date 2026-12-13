# 0007. stdio as the default MCP transport, HTTP with OAuth 2.1 for shared deployments

**Status:** Accepted (v1.0.0)

## Context

The MCP server must be easy to run on a developer machine, and in production it should
be a shared service reached by several clients with their own identities.

## Decision

Support both standard MCP transports. stdio is the default: the chat launches the server
as a subprocess and no port is opened. Streamable HTTP (`--http`) is for shared
deployments and acts as an OAuth 2.1 resource server: it validates JWT signature (JWKS),
issuer, audience, expiry and scope, and publishes RFC 9728 protected resource metadata.
The server refuses to listen outside `localhost` without authorization unless
`MCP_ALLOW_UNAUTHENTICATED=1` is set explicitly. An in-process mode exists for tests.

## Consequences

- No identity infrastructure is needed to develop or evaluate.
- The server holds no credentials of its own; identity comes from the organization's
  provider (Keycloak, Entra ID or any OIDC provider).
- The backend and the dashboard are not authenticated yet; extending the same JWT
  validation to them is on the roadmap.
