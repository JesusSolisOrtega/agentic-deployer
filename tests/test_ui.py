"""
E2E Test of the HITL interface using Playwright.

Flows:
  1. Approve: create a safe intent → open the panel → click "Aprobar" → success
     toast and the "Aprobados hoy" counter matches GET /hitl/stats.
  2. Polling: a request created after the page loaded appears without reloading.
  3. Untrusted data: agent-generated fields are rendered as text, never as HTML.

Requirements:
  - The FastAPI server must be running at http://localhost:8000
  - Run: pip install pytest-playwright && playwright install chromium
"""

from __future__ import annotations

import json
import re
import socket

import pytest
from playwright.sync_api import Page, expect

# ---------------------------------------------------------------------------
# Test data
# ---------------------------------------------------------------------------

SAFE_INTENT: dict[str, object] = {
    "name": "test-e2e-service",
    "image": "docker.io/library/nginx:1.25.3",
    "internal_port": 8080,
    "cpu": "250m",
    "ram": "128Mi",
}

API_BASE = "http://localhost:8000"
FRONTEND_URL = f"{API_BASE}/frontend/index.html"


def _server_running(host: str = "localhost", port: int = 8000) -> bool:
    """Returns True if something is listening on the FastAPI port."""
    try:
        with socket.create_connection((host, port), timeout=1):
            return True
    except OSError:
        return False


# ---------------------------------------------------------------------------
# E2E Test
# ---------------------------------------------------------------------------

@pytest.mark.e2e
@pytest.mark.skipif(
    not _server_running(),
    reason="E2E requires the FastAPI server at http://localhost:8000 (run uvicorn first)",
)
class TestHITLPanel:
    """End-to-end tests for the Human-in-the-Loop panel."""

    def test_approve_deployment_shows_success_toast(self, page: Page) -> None:
        """
        Complete flow: create intent → open panel → approve → see toast.
        """
        # ── 1. Create a pending deployment via API ────────────────────────
        response = page.request.post(
            f"{API_BASE}/mcp/intent",
            data=SAFE_INTENT,
        )
        assert response.ok, f"POST /mcp/intent failed: {response.status} — {response.text()}"
        intent_data = response.json()
        deployment_id = intent_data["id"]
        assert intent_data["status"] == "PENDING_APPROVAL"

        # ── 2. Open the HITL panel ─────────────────────────────────────────
        page.goto(FRONTEND_URL)

        # ── 3. Wait for the table to load with our deployment ──────────────
        #    Search for the row containing the created deployment ID
        row = page.locator("tr", has_text=deployment_id)
        expect(row).to_be_visible(timeout=5000)

        # Verify that the service name appears in the table
        expect(row.locator("td", has_text="test-e2e-service")).to_be_visible()

        # ── 4. Click the "Aprobar" button in that row ───────────────────────
        approve_btn = row.locator("button.btn--approve")
        expect(approve_btn).to_be_visible()
        approve_btn.click()

        # ── 5. Validate that the success toast appears ───────────────────────
        toast = page.locator("#toast")
        expect(toast).to_have_class(re.compile(r"visible"), timeout=10000)

        # Verify the text of the success message (this is still in Spanish in the UI)
        toast_message = page.locator("#toast-message")
        expect(toast_message).to_contain_text("Despliegue simulado con éxito")

        # ── 6. Counters come from the backend, not from a per-tab variable ───
        stats = page.request.get(f"{API_BASE}/hitl/stats").json()
        expect(page.locator("#stat-approved")).to_have_text(
            str(stats["approved_today"]), timeout=5000
        )

    def test_new_request_appears_without_reload(self, page: Page) -> None:
        """The dashboard polls GET /hitl/pending, so new requests show up on their own."""
        page.goto(FRONTEND_URL)
        expect(page.locator("#stat-api")).to_contain_text("Online", timeout=5000)

        response = page.request.post(
            f"{API_BASE}/mcp/intent",
            data={**SAFE_INTENT, "name": "test-e2e-polling"},
        )
        assert response.ok, response.text()
        deployment_id = response.json()["id"]

        # One polling period is 3 s; allow two.
        expect(page.locator("tr", has_text=deployment_id)).to_be_visible(timeout=7000)

        # Leave the shared queue clean for other tests.
        page.request.post(f"{API_BASE}/hitl/reject/{deployment_id}")

    def test_untrusted_fields_are_rendered_as_text(self, page: Page) -> None:
        """A malicious record must not inject markup or script into the operator's page."""
        payload = '<img id="xss-probe" src="x" onerror="window.__xss=1">'
        malicious = [{
            "id": "abc12345",
            "status": "PENDING_APPROVAL",
            "result_url": None,
            "intent": {
                "name": payload,
                "action": "CREATE",
                "image": f'nginx:1.25"><b id="xss-attr">{payload}',
                "internal_port": 8080,
                "cpu": payload,
                "ram": "128Mi",
            },
        }]
        # The backend validator already rejects such names; this test checks the
        # second line of defence, so the response is stubbed in the browser.
        page.route(
            "**/hitl/pending",
            lambda route: route.fulfill(
                status=200, content_type="application/json", body=json.dumps(malicious)
            ),
        )
        page.goto(FRONTEND_URL)

        row = page.locator("tr", has_text="abc12345")
        expect(row).to_be_visible(timeout=5000)
        expect(row.locator("td").nth(1)).to_have_text(payload)
        assert page.locator("#xss-probe").count() == 0
        assert page.locator("#xss-attr").count() == 0
        assert page.evaluate("window.__xss") is None
