"""
Fake Kubernetes/OKD adapter.

Implements the DeployPort without depending on a real cluster.
Simulates generating a YAML and returns a mock URL.
"""

from __future__ import annotations

import os
from pathlib import Path

import yaml

from app.domain.models import DeploymentAction, DeploymentIntent
from app.domain.ports import DeployPort

# Where the simulated manifests are written (MANIFESTS_DIR; default ./outputs).
OUTPUT_DIR = Path(os.getenv("MANIFESTS_DIR") or Path(os.getcwd()) / "outputs")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


class _ManifestDumper(yaml.SafeDumper):
    """Writes repeated values in full: Kubernetes manifests do not use YAML anchors."""

    def ignore_aliases(self, data: object) -> bool:
        return True


def _manifest_path(name: str) -> Path:
    """Manifest file for `name`, guaranteed to stay inside OUTPUT_DIR."""
    path = (OUTPUT_DIR / f"{name}.yaml").resolve()
    if path.parent != OUTPUT_DIR.resolve():
        raise ValueError(f"Service name '{name}' resolves outside the manifests directory")
    return path


class FakeK8sAdapter(DeployPort):
    """
    Deployment adapter for local testing and development.

    Generates a simulated YAML, prints it to the console, and returns
    a mock URL as if the service were deployed on OKD.
    """

    def deploy(self, intent: DeploymentIntent) -> str:
        if intent.action == DeploymentAction.DELETE:
            return self._simulate_delete(intent)
        return self._simulate_create(intent)

    def _simulate_create(self, intent: DeploymentIntent) -> str:
        """Simulates a CREATE on OKD and saves the manifest."""
        name = intent.name
        labels = {"app": name}
        manifests: list[dict] = [
            {
                "apiVersion": "apps/v1",
                "kind": "Deployment",
                "metadata": {"name": name, "labels": labels},
                "spec": {
                    "replicas": 1,
                    "selector": {"matchLabels": labels},
                    "template": {
                        "metadata": {"labels": labels},
                        "spec": {
                            "containers": [{
                                "name": name,
                                "image": intent.image,
                                "ports": [{"containerPort": intent.internal_port}],
                                "resources": {"requests": {"cpu": intent.cpu, "memory": intent.ram}},
                            }],
                        },
                    },
                },
            },
            {
                "apiVersion": "v1",
                "kind": "Service",
                "metadata": {"name": f"{name}-svc"},
                "spec": {
                    "selector": labels,
                    "ports": [{"protocol": "TCP", "port": 80, "targetPort": intent.internal_port}],
                },
            },
            {
                "apiVersion": "networking.k8s.io/v1",
                "kind": "Ingress",
                "metadata": {"name": f"{name}-ingress"},
                "spec": {
                    "rules": [{
                        "host": f"{name}.apps.universidad.edu",
                        "http": {"paths": [{
                            "path": "/",
                            "pathType": "Prefix",
                            "backend": {"service": {"name": f"{name}-svc", "port": {"number": 80}}},
                        }]},
                    }],
                },
            },
        ]
        # Serialized, never concatenated: a value can never add keys or documents
        # to the manifest, whatever it contains (defence in depth after the validator).
        fake_yaml = yaml.dump_all(
            manifests, Dumper=_ManifestDumper, sort_keys=False, explicit_start=True, allow_unicode=True
        )

        # Save to file to have evidence of the "Golden Path"
        output_file = _manifest_path(intent.name)
        output_file.write_text(fake_yaml)

        print("=" * 60)
        print(f"🚀 K8s ADAPTER -- Manifest generated at: {output_file}")
        print("=" * 60)

        return f"https://{intent.name}.apps.universidad.edu"

    def _simulate_delete(self, intent: DeploymentIntent) -> str:
        """Simulates a DELETE on OKD."""
        # If the previous manifest exists, we delete it (simulating the delete applied)
        output_file = _manifest_path(intent.name)
        deleted = False
        if output_file.exists():
            output_file.unlink()
            deleted = True

        print("=" * 60)
        print(f"🗑️  K8s ADAPTER -- Deletion of '{intent.name}'")
        if deleted:
            print(f"   File {output_file.name} deleted.")
        print("=" * 60)

        return f"https://{intent.name}.apps.universidad.edu [DELETED]"
