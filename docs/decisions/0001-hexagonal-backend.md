# 0001. Hexagonal backend with ports for the cluster and the repository

**Status:** Accepted (v1.0.0)

## Context

The system must validate and record deployment requests long before it can talk to a
real cluster, and the target platform (OpenShift, plain Kubernetes, GitOps) may change.
The security rules are the most critical code and must be testable without I/O.

## Decision

Split the backend into domain (`app/domain`), application (`app/application`) and
infrastructure (`app/infrastructure`). The domain defines `DeploymentIntent`,
`DeploymentRecord`, the request states and two ports: `DeployPort` (apply or delete a
workload) and `DeploymentRepositoryPort` (persistence). `SecurityContextValidator` is
pure logic with no I/O. FastAPI, SQLite and `FakeK8sAdapter` are adapters.

## Consequences

- The validator is covered by property-based and mutation tests (105 of 105 mutants
  killed) without a database or network.
- A real cluster adapter or PostgreSQL repository replaces an adapter without touching
  the domain (see [Extending](../extending.md)).
- More files and indirection than a single FastAPI module would need.
