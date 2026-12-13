# 0005. Deterministic grounding of the agent's replies

**Status:** Accepted (v1.0.0)

## Context

Small models sometimes announce that a request "has been registered", or quote a
request ID, when no tool was called, or copy the example ID from the system prompt. In
a HITL workflow this is the worst failure: the researcher believes a request is queued
when it is not.

## Decision

After the LLM answers, `app/agent_layer/grounding.py` checks the reply: every request ID
it quotes must come from a tool result or from the user, and a registration claim
requires a request the backend accepted. Statements about the future ("once it is
registered") are not treated as claims. When the check fails, the chat adds a warning
to the reply. The check does not call any model.

## Consequences

- False claims become visible to the user instead of silently misleading them.
- The claim patterns are language-specific (Spanish today) and need maintenance when the
  prompt or language changes.
