# 0002. MCP as the only boundary between the agent and the backend

**Status:** Accepted (v1.0.0)

## Context

The agent must be able to change LLM provider without rewriting the tools, and other
clients (Claude Code, IDEs, automations) should reach the same catalog with the same
validation. Function-calling formats differ between providers.

## Decision

The tools live in an MCP server (`app/agent_layer/mcp_server.py`, official MCP SDK).
The chat is an ordinary MCP client: it discovers tools with `tools/list`, translates the
schemas to the provider's function-calling format (`mcp_catalog.py`) and invokes them
with `tools/call`. The MCP server is the only component that calls `POST /mcp/intent`.

## Consequences

- Six LLM providers (and a fake engine for tests) share one catalog; adding a provider
  does not touch the tools.
- Claude Code and the MCP Inspector use the same server as the chat.
- One extra process (stdio) or service (HTTP); the measured cost is 1.3 ms per call over
  stdio, negligible next to the LLM.
