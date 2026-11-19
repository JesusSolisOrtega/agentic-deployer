"""Measures the deterministic part of a request (thesis §9.2.5): validator, registration, approval.

    python scripts/benchmark_backend.py              # 200 requests
    python scripts/benchmark_backend.py --requests 1000

Runs the FastAPI application in process (TestClient) against a throwaway database
and manifests folder, so no server is needed and no real data is touched.
"""

from __future__ import annotations

import argparse
import io
import os
import statistics
import sys
import tempfile
import time
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

PAYLOAD = {"action": "CREATE", "image": "docker.io/nginxinc/nginx-unprivileged:1.31-alpine",
           "internal_port": 8080, "cpu": "500m", "ram": "256Mi"}


def _row(label: str, samples: list[float], unit: str) -> str:
    ordered = sorted(samples)
    p95 = ordered[min(len(ordered) - 1, int(0.95 * len(ordered)))]
    return f"{label:<38} {statistics.median(ordered):>9.3f} {p95:>9.3f}  {unit}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--requests", type=int, default=200)
    args = parser.parse_args(argv)

    workdir = Path(tempfile.mkdtemp(prefix="backend-bench-"))
    os.environ["DATABASE_PATH"] = str(workdir / "bench.db")
    os.environ["MANIFESTS_DIR"] = str(workdir / "manifests")

    from fastapi.testclient import TestClient

    from app.application.security_validator import SecurityContextValidator
    from app.domain.models import DeploymentIntent
    from app.infrastructure.main import app

    validator = SecurityContextValidator()
    intent = DeploymentIntent(name="congreso-ia", **PAYLOAD)
    validation = []
    for _ in range(args.requests * 10):
        start = time.perf_counter()
        validator.validate(intent)
        validation.append((time.perf_counter() - start) * 1e6)

    client = TestClient(app)
    registration, approval = [], []
    with redirect_stdout(io.StringIO()):  # the adapter prints every manifest it writes
        for n in range(args.requests):
            start = time.perf_counter()
            response = client.post("/mcp/intent", json={"name": f"svc-{n}", **PAYLOAD})
            registration.append((time.perf_counter() - start) * 1e3)
            start = time.perf_counter()
            client.post(f"/hitl/approve/{response.json()['id']}")
            approval.append((time.perf_counter() - start) * 1e3)

    print(f"{'step':<38} {'median':>9} {'p95':>9}")
    print(_row("security validator", validation, "µs"))
    print(_row("POST /mcp/intent (validate + SQLite)", registration, "ms"))
    print(_row("POST /hitl/approve (FSM + YAML)", approval, "ms"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
