"""
Tests for the researcher-facing GET /hitl/status/{id} endpoint.

Verifies:
- Returns 404 for unknown deployment IDs.
- Returns correct status and message for each FSM state
  (PENDING_APPROVAL, DEPLOYED, REJECTED).
- Status message is human-readable (not raw enum value).
- FSM transitions are atomic (no double deployment) and DELETE ends in DELETED.
- GET /hitl/stats counters come from persisted state.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.infrastructure.main import app, repository
from app.infrastructure.repository import SQLiteDeploymentRepository

client = TestClient(app)


@pytest.fixture(autouse=True)
def _clean_store() -> Iterator[None]:
    """Cleans the SQLite store before and after each test."""
    with sqlite3.connect(repository.db_path) as conn:
        conn.execute("DELETE FROM deployments")
    yield
    with sqlite3.connect(repository.db_path) as conn:
        conn.execute("DELETE FROM deployments")


def _create_pending(name: str = "test-service") -> str:
    """Helper: POST a valid intent and return the deployment ID."""
    response = client.post(
        "/mcp/intent",
        json={
            "name": name,
            "action": "CREATE",
            "image": "docker.io/library/nginx:1.25.3",
            "internal_port": 8080,
            "cpu": "250m",
            "ram": "128Mi",
        },
    )
    assert response.status_code == 201, response.text
    return str(response.json()["id"])


class TestStatusEndpoint:
    """Tests for GET /hitl/status/{deployment_id}."""

    def test_unknown_id_returns_404(self) -> None:
        """Unknown deployment ID should return HTTP 404."""
        response = client.get("/hitl/status/dep-nonexistent")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_pending_approval_returns_correct_status(self) -> None:
        """A freshly created intent should be PENDING_APPROVAL."""
        dep_id = _create_pending()

        response = client.get(f"/hitl/status/{dep_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == dep_id
        assert data["status"] == "PENDING_APPROVAL"
        assert data["message"]  # non-empty human-readable message
        assert "queued" in data["message"].lower() or "awaiting" in data["message"].lower()

    def test_deployed_status_after_approval(self) -> None:
        """After approval, status endpoint should reflect DEPLOYED."""
        dep_id = _create_pending()

        # Approve via HITL endpoint
        approve_resp = client.post(f"/hitl/approve/{dep_id}")
        assert approve_resp.status_code == 200

        response = client.get(f"/hitl/status/{dep_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "DEPLOYED"
        assert "deployed" in data["message"].lower() or "success" in data["message"].lower()

    def test_rejected_status_after_rejection(self) -> None:
        """After rejection, status endpoint should reflect REJECTED."""
        dep_id = _create_pending()

        # Reject via HITL endpoint
        reject_resp = client.post(f"/hitl/reject/{dep_id}")
        assert reject_resp.status_code == 200

        response = client.get(f"/hitl/status/{dep_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "REJECTED"
        assert "rejected" in data["message"].lower()

    def test_response_includes_deployment_metadata(self) -> None:
        """Status response must include name, image and port fields."""
        dep_id = _create_pending(name="metadata-check")

        response = client.get(f"/hitl/status/{dep_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "metadata-check"
        assert "nginx" in data["image"]
        assert data["port"] == 8080

    def test_status_endpoint_does_not_mutate_state(self) -> None:
        """Calling GET /hitl/status must not change the FSM state."""
        dep_id = _create_pending()

        # Call status multiple times
        for _ in range(3):
            resp = client.get(f"/hitl/status/{dep_id}")
            assert resp.status_code == 200
            assert resp.json()["status"] == "PENDING_APPROVAL"


class TestTransitions:
    """FSM transitions triggered by the HITL endpoints."""

    def test_approved_delete_ends_in_deleted(self) -> None:
        """An approved DELETE intent must end in DELETED, not DEPLOYED."""
        response = client.post(
            "/mcp/intent", json={"name": "old-service", "action": "DELETE"}
        )
        assert response.status_code == 201, response.text
        dep_id = response.json()["id"]

        assert client.post(f"/hitl/approve/{dep_id}").status_code == 200

        data = client.get(f"/hitl/status/{dep_id}").json()
        assert data["status"] == "DELETED"
        assert "decommissioning" in data["message"].lower()

    def test_second_approval_is_rejected(self) -> None:
        """A request that already left PENDING_APPROVAL cannot be approved again."""
        dep_id = _create_pending()
        assert client.post(f"/hitl/approve/{dep_id}").status_code == 200
        assert client.post(f"/hitl/approve/{dep_id}").status_code == 409
        assert client.post(f"/hitl/reject/{dep_id}").status_code == 409

    def test_concurrent_approvals_deploy_once(self) -> None:
        """Simultaneous approvals of one request must deploy it exactly once."""
        from concurrent.futures import ThreadPoolExecutor

        dep_id = _create_pending("race-service")
        with ThreadPoolExecutor(max_workers=8) as pool:
            codes = list(
                pool.map(
                    lambda _: client.post(f"/hitl/approve/{dep_id}").status_code,
                    range(20),
                )
            )
        assert codes.count(200) == 1
        assert codes.count(409) == 19


class TestStatsEndpoint:
    """GET /hitl/stats feeds the dashboard counters from persisted state."""

    def test_counts_pending_and_todays_decisions(self) -> None:
        assert client.get("/hitl/stats").json() == {
            "pending": 0,
            "approved_today": 0,
            "rejected_today": 0,
        }
        approved = _create_pending("svc-approved")
        rejected = _create_pending("svc-rejected")
        _create_pending("svc-waiting")
        client.post(f"/hitl/approve/{approved}")
        client.post(f"/hitl/reject/{rejected}")

        assert client.get("/hitl/stats").json() == {
            "pending": 1,
            "approved_today": 1,
            "rejected_today": 1,
        }

    def test_old_decisions_are_not_counted_today(self) -> None:
        dep_id = _create_pending("svc-yesterday")
        client.post(f"/hitl/approve/{dep_id}")
        with sqlite3.connect(repository.db_path) as conn:
            conn.execute(
                "UPDATE deployments SET updated_at = ? WHERE id = ?",
                ("2000-01-01T00:00:00+00:00", dep_id),
            )
        assert client.get("/hitl/stats").json()["approved_today"] == 0


def test_repository_migrates_legacy_schema(tmp_path: Path) -> None:
    """A database created before `updated_at` existed keeps working."""
    db_file = str(tmp_path / "legacy.db")
    with sqlite3.connect(db_file) as conn:
        conn.execute(
            "CREATE TABLE deployments (id TEXT PRIMARY KEY, intent_json TEXT NOT NULL,"
            " status TEXT NOT NULL, result_url TEXT)"
        )
        conn.execute(
            "INSERT INTO deployments VALUES (?, ?, ?, NULL)",
            ("legacy01", '{"name": "legacy-svc", "action": "DELETE"}', "PENDING_APPROVAL"),
        )
    repo = SQLiteDeploymentRepository(db_file)
    record = repo.get("legacy01")
    assert record is not None and record.intent.name == "legacy-svc"
    repo.save(record)
    since = datetime(2000, 1, 1).astimezone()
    assert repo.count_by_status_since(since) == {"PENDING_APPROVAL": 1}


def test_manifest_is_structurally_safe(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Values are serialized, so even a hostile value cannot add YAML keys or documents."""
    import yaml

    from app.domain.models import DeploymentIntent
    from app.infrastructure import fake_k8s_adapter

    monkeypatch.setattr(fake_k8s_adapter, "OUTPUT_DIR", tmp_path)
    hostile = "docker.io/library/nginx:1.25\n      securityContext:\n        privileged: true\n---\nkind: Pod"
    intent = DeploymentIntent.model_construct(  # bypasses validation on purpose
        name="svc", action="CREATE", image=hostile, internal_port=8080,
        cpu="250m", ram="128Mi", storage=None, env_vars={},
    )
    fake_k8s_adapter.FakeK8sAdapter().deploy(intent)

    documents = list(yaml.safe_load_all((tmp_path / "svc.yaml").read_text()))
    assert [d["kind"] for d in documents] == ["Deployment", "Service", "Ingress"]
    container = documents[0]["spec"]["template"]["spec"]["containers"][0]
    assert container["image"] == hostile
    assert "securityContext" not in container


def test_manifest_has_no_yaml_anchors(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The labels repeated in metadata, selector and template are written out in full."""
    from app.domain.models import DeploymentAction, DeploymentIntent
    from app.infrastructure import fake_k8s_adapter

    monkeypatch.setattr(fake_k8s_adapter, "OUTPUT_DIR", tmp_path)
    intent = DeploymentIntent(name="web", action=DeploymentAction.CREATE, image="docker.io/library/nginx:1.27",
                              internal_port=8080, cpu="250m", ram="128Mi")
    fake_k8s_adapter.FakeK8sAdapter().deploy(intent)

    text = (tmp_path / "web.yaml").read_text()
    assert "&id" not in text and "*id" not in text
    assert text.count("app: web") == 4  # metadata, selector, template and service


def test_manifest_path_cannot_escape_output_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.infrastructure import fake_k8s_adapter

    monkeypatch.setattr(fake_k8s_adapter, "OUTPUT_DIR", tmp_path)
    with pytest.raises(ValueError, match="outside"):
        fake_k8s_adapter._manifest_path("../escape")
