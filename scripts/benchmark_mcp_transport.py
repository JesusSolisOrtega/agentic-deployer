"""Measures the cost of each MCP transport per tool call (thesis §6.1.2).

The call is `deploy_database` with an engine the catalog does not offer: the
server answers it without contacting the backend, so the time measured is the
protocol and transport alone, not the backend or the LLM.

    python scripts/benchmark_mcp_transport.py            # 300 calls per transport
    python scripts/benchmark_mcp_transport.py --calls 1000 --transports stdio http

For `http` the script starts its own MCP server on a free loopback port (no
authorization, as allowed on 127.0.0.1) and stops it at the end.
"""

from __future__ import annotations

import argparse
import logging
import os
import socket
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.agent_layer.mcp_client import TRANSPORTS, create_tool_gateway  # noqa: E402

CALL = ("deploy_database", {"db_type": "oracle", "version": "19", "storage_gb": 1, "project_name": "bench"})
WARMUP = 20


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _start_http_server() -> tuple[subprocess.Popen[bytes], str]:
    port = _free_port()
    env = {**os.environ, "PYTHONPATH": str(ROOT)}
    for name in ("MCP_AUTH_ISSUER", "MCP_AUTH_JWKS_URL", "MCP_RESOURCE_URL", "MCP_AUTH_SCOPES"):
        env.pop(name, None)
    process = subprocess.Popen(
        [sys.executable, "-m", "app.agent_layer.mcp_server", "--http", "--host", "127.0.0.1", "--port", str(port)],
        cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    for _ in range(100):
        try:
            socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
            return process, f"http://127.0.0.1:{port}/mcp"
        except OSError:
            time.sleep(0.1)
    process.terminate()
    raise RuntimeError("the MCP HTTP server did not start")


def measure(transport: str, calls: int) -> list[float]:
    """Milliseconds per call, after a warm-up."""
    gateway = create_tool_gateway(transport)
    try:
        name, arguments = CALL
        tool = gateway.tool_registry[name]
        result = tool(**arguments)
        if "error" not in (result if isinstance(result, dict) else {"error": result}):
            raise RuntimeError(f"unexpected result over {transport}: {result!r}")
        for _ in range(WARMUP):
            tool(**arguments)
        samples = []
        for _ in range(calls):
            start = time.perf_counter()
            tool(**arguments)
            samples.append((time.perf_counter() - start) * 1000)
        return samples
    finally:
        gateway.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--calls", type=int, default=300)
    parser.add_argument("--transports", nargs="+", choices=TRANSPORTS, default=["inprocess", "stdio", "http"])
    args = parser.parse_args(argv)
    logging.disable(logging.INFO)  # the HTTP client logs every request

    server = None
    print(f"{'transport':<10} {'calls':>6} {'median ms':>10} {'p95 ms':>8} {'mean ms':>8}")
    try:
        for transport in args.transports:
            if transport == "http":
                server, url = _start_http_server()
                os.environ["MCP_SERVER_URL"] = url
                os.environ.pop("MCP_AUTH_TOKEN", None)
            samples = sorted(measure(transport, args.calls))
            p95 = samples[min(len(samples) - 1, int(0.95 * len(samples)))]
            print(f"{transport:<10} {len(samples):>6} {statistics.median(samples):>10.2f} "
                  f"{p95:>8.2f} {statistics.fmean(samples):>8.2f}")
    finally:
        if server is not None:
            server.terminate()
            server.wait(timeout=10)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
