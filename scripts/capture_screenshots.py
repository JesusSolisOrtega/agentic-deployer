"""Captures the screenshots of the thesis (Figures 17 and 19) from the running system.

    python scripts/capture_screenshots.py                      # default local model (Granite 4.0 H-Tiny)
    python scripts/capture_screenshots.py --model hf.co/ibm-granite/granite-4.0-h-tiny-GGUF:Q4_K_M

The script starts a throwaway backend and the chat (Streamlit, MCP over stdio),
seeds the backend with a few decided requests so the dashboard counters are not
empty, asks the agent for the congress website (Chapter 9, scenario 1) through the
real chat page, and photographs:

    memoria/img/chat_hitl_notification.png   the chat with the "Mis solicitudes pendientes" panel
    memoria/img/dashboard_hitl.png           the HITL dashboard with that request pending

Needs Ollama and Playwright's Chromium (`playwright install chromium`).
"""

from __future__ import annotations

import argparse
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import requests
from playwright.sync_api import TimeoutError as PlaywrightTimeout
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.agent_layer.agent import DEFAULT_OLLAMA_MODEL  # noqa: E402

IMAGES = ROOT / "memoria" / "img"
REQUEST = ("Hola, necesito publicar la web del congreso de Inteligencia Artificial 2026 del "
           "departamento. Esperamos unos 200 asistentes. ¿Puedes gestionarlo?")
NGINX = "docker.io/nginxinc/nginx-unprivileged:1.31-alpine"
# Requests decided earlier the same day: they fill the dashboard counters.
HISTORY = [
    ({"name": "cms-matematicas", "image": "harbor.universidad.edu/sic/wordpress:6.8.3-apache-8080",
      "internal_port": 8080, "cpu": "500m", "ram": "1024Mi"}, "approve"),
    ({"name": "genomica-postgres", "image": "docker.io/library/postgres:16", "internal_port": 5432,
      "cpu": "1", "ram": "2Gi", "storage": "20Gi"}, "approve"),
    ({"name": "jornadas-doctorado", "image": NGINX, "internal_port": 8080, "cpu": "250m", "ram": "128Mi"},
     "approve"),
    ({"name": "web-pruebas-tmp", "image": NGINX, "internal_port": 8080, "cpu": "250m", "ram": "128Mi"},
     "reject"),
]


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _wait_http(url: str, seconds: float = 60) -> None:
    deadline = time.time() + seconds
    while time.time() < deadline:
        try:
            if requests.get(url, timeout=1).status_code < 500:
                return
        except requests.RequestException:
            pass
        time.sleep(0.3)
    raise RuntimeError(f"{url} did not answer")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", default=DEFAULT_OLLAMA_MODEL, help="Ollama model of the chat")
    parser.add_argument("--attempts", type=int, default=3,
                        help="new chat sessions to try if the agent asks instead of registering")
    parser.add_argument("--out", type=Path, default=IMAGES)
    args = parser.parse_args(argv)

    workdir = Path(tempfile.mkdtemp(prefix="screenshots-"))
    backend_port, chat_port = _free_port(), _free_port()
    backend = f"http://127.0.0.1:{backend_port}"
    env = {**os.environ, "PYTHONPATH": str(ROOT), "DATABASE_PATH": str(workdir / "backend.db"),
           "MANIFESTS_DIR": str(workdir / "manifests"), "BACKEND_URL": backend,
           "LLM_PROVIDER": "ollama", "OLLAMA_MODEL": args.model, "MCP_TRANSPORT": "stdio"}
    processes = [
        subprocess.Popen([sys.executable, "-m", "uvicorn", "app.infrastructure.main:app",
                          "--port", str(backend_port)], cwd=ROOT, env=env,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL),
        subprocess.Popen([sys.executable, "-m", "streamlit", "run", "app/agent_layer/chat_app.py",
                          "--server.headless", "true", "--server.port", str(chat_port),
                          "--browser.gatherUsageStats", "false"], cwd=ROOT, env=env,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL),
    ]
    try:
        _wait_http(f"{backend}/health")
        _wait_http(f"http://127.0.0.1:{chat_port}")
        for payload, decision in HISTORY:
            created = requests.post(f"{backend}/mcp/intent", json={"action": "CREATE", **payload}, timeout=10)
            created.raise_for_status()
            requests.post(f"{backend}/hitl/{decision}/{created.json()['id']}", timeout=10).raise_for_status()

        args.out.mkdir(parents=True, exist_ok=True)
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 1000}, device_scale_factor=2)
            request_id = None
            for attempt in range(1, args.attempts + 1):
                page.goto(f"http://127.0.0.1:{chat_port}")
                page.get_by_placeholder("Escribe tu solicitud…").fill(REQUEST)
                page.keyboard.press("Enter")
                try:
                    page.get_by_text("Mis solicitudes pendientes").wait_for(timeout=180_000)
                except PlaywrightTimeout:
                    print(f"attempt {attempt}: the agent did not register a request", flush=True)
                    continue
                pending = requests.get(f"{backend}/hitl/pending", timeout=10).json()
                request_id = pending[-1]["id"] if pending else None
                break
            if request_id is None:
                raise RuntimeError("no request was registered; try another --model or more --attempts")
            page.wait_for_timeout(1500)
            page.screenshot(path=str(args.out / "chat_hitl_notification.png"), full_page=True)

            dashboard = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
            dashboard.goto(f"{backend}/frontend/index.html")
            dashboard.locator("tr", has_text=request_id).wait_for(timeout=15_000)
            dashboard.wait_for_timeout(1000)
            dashboard.screenshot(path=str(args.out / "dashboard_hitl.png"), full_page=True)
            browser.close()

        record = requests.get(f"{backend}/hitl/status/{request_id}", timeout=10).json()
        stats = requests.get(f"{backend}/hitl/stats", timeout=10).json()
        print(f"request {request_id}: {record}")
        print(f"dashboard counters: {stats}")
        print(f"screenshots in {args.out}")
    finally:
        for process in processes:
            process.terminate()
        for process in processes:
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
        shutil.rmtree(workdir, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
