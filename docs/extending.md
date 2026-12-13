# Extending

The extension points follow the hexagonal layout (see
[ADR 0001](decisions/0001-hexagonal-backend.md)): adapters change, the domain does not.

## Deploying to a real cluster

`FakeK8sAdapter` writes the manifests of approved requests to `MANIFESTS_DIR`. To apply
them to Kubernetes or OpenShift, implement `DeployPort` (`app/domain/ports.py`):

```python
# app/infrastructure/k8s_adapter.py
from kubernetes import client, config

from app.domain.models import DeploymentAction, DeploymentIntent
from app.domain.ports import DeployPort


class KubernetesAdapter(DeployPort):
    def __init__(self, namespace: str, kubeconfig: str | None = None) -> None:
        self.namespace = namespace
        if kubeconfig:
            config.load_kube_config(config_file=kubeconfig)
        else:
            config.load_incluster_config()
        self.apps = client.AppsV1Api()

    def deploy(self, intent: DeploymentIntent) -> str:
        if intent.action == DeploymentAction.DELETE:
            self.apps.delete_namespaced_deployment(intent.name, self.namespace)
            return f"{intent.name} deleted"
        # Build and apply the Deployment, Service and Ingress (or Route) here.
        ...
        return f"https://{intent.name}.apps.example.org"
```

Then replace the adapter where the backend wires its dependencies
(`app/infrastructure/main.py`):

```python
k8s_adapter = KubernetesAdapter(namespace="idp-workloads")
```

The manifests `FakeK8sAdapter` generates (Deployment, Service and Ingress) are a good
starting point for the objects to apply. A GitOps adapter that commits them to a
repository reconciled by Argo CD or Flux fits the same port.

## Security policies

`SecurityContextValidator` (`app/application/security_validator.py`) holds the rules:

| Setting | Default | Purpose |
|---|---|---|
| `ALLOWED_REGISTRIES` | `docker.io/`, `quay.io/`, `harbor.universidad.edu/` | Trusted image registries |
| `MAX_CPU_MILLICORES` | 4000 | CPU limit per request |
| `MAX_RAM_MI` | 8192 | Memory limit per request |
| `FORBIDDEN_ENV_KEYS` | `password`, `secret`, `token`, `key`, `credential` | Environment variable names that must go to a Secret instead |

The rules are covered by property-based tests (`app/tests/test_security.py`) and by
mutation testing; update the tests with the rule.

## New tools

Tools are functions decorated with `@mcp_server.tool()` in
`app/agent_layer/mcp_server.py`. Type hints and `Field` descriptions become the JSON
Schema that every client sees, and the chat discovers new tools at start-up without
changes to the orchestrator. Keep the contract narrow
([ADR 0003](decisions/0003-service-specific-tool-catalog.md)):

- fix image, port and resources in the tool; ask the model only for business facts;
- normalize names with `_service_name()` and send the intent with `_send_intent()`;
- describe when a parameter must be omitted, so the model does not invent it;
- add the tool to the map of request types to tools in `SYSTEM_PROMPT`
  (`app/agent_layer/chat_app.py`), and to the evaluation scenarios if it covers a new
  kind of request.

## Persistence

The prototype uses SQLite (`SQLiteDeploymentRepository`). For several workers or high
availability, implement `DeploymentRepositoryPort` over PostgreSQL and instantiate it in
`app/infrastructure/main.py`. The approval endpoints serialize state transitions with a
process-level lock; with several processes, the repository must guarantee the same with
a conditional update or a row lock.
