# 0004. Mandatory human approval before any change reaches the cluster

**Status:** Accepted (v1.0.0)

## Context

LLM output is stochastic. Even with a constrained catalog and a validator, a request can
be valid and still wrong (a misread name, an unexpected size), and deployments consume
shared infrastructure.

## Decision

Every accepted intent is stored as `PENDING_APPROVAL`. Only an operator, from the HITL
dashboard, can move it to `APPROVED`, which runs the adapter (`DEPLOYED`, `DELETED` or
`FAILED`), or to `REJECTED`. A decided request cannot be decided again. The researcher
follows the state from the chat (`GET /hitl/status/{id}`).

## Consequences

- No model behaviour can change the cluster on its own.
- The operator stays in the loop for every request; at scale, low-risk requests could
  get policy-based auto-approval, which would need its own decision record.
- Operators can only approve or reject; editing a request before approval is future work.
