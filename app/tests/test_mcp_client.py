"""
The agent as an MCP client: stdio and Streamable HTTP transports, and the
OAuth 2.1 bearer-token authorization of the HTTP server.

The transport tests start the real MCP server as a separate process.
"""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import threading
import time
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any

import anyio
import jwt
import pytest
import requests
from cryptography.hazmat.primitives.asymmetric import rsa

from app.agent_layer.mcp_auth import JWTTokenVerifier, auth_from_env
from app.agent_layer.mcp_client import create_tool_gateway
from app.agent_layer.mcp_server import TOOL_DEFINITIONS

ROOT = Path(__file__).resolve().parents[2]
ISSUER = "https://idp.universidad.test/realms/sic"


# ---------------------------------------------------------------------------
# Tokens
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def signing_key() -> rsa.RSAPrivateKey:
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


def _token(key: rsa.RSAPrivateKey, audience: str, *, scope: str = "sic:deploy", issuer: str = ISSUER,
           expires_in: int = 300) -> str:
    now = int(time.time())
    claims = {"iss": issuer, "aud": audience, "sub": "chat-sic", "azp": "chat-sic",
              "scope": scope, "iat": now, "exp": now + expires_in}
    return jwt.encode(claims, key, algorithm="RS256", headers={"kid": "test-key"})


class TestJWTTokenVerifier:
    AUDIENCE = "https://mcp.universidad.test/mcp"

    def _verify(self, key: rsa.RSAPrivateKey, token: str) -> object:
        verifier = JWTTokenVerifier(issuer=ISSUER, audience=self.AUDIENCE, key_resolver=lambda _t: key.public_key())
        return anyio.run(verifier.verify_token, token)

    def test_valid_token(self, signing_key: rsa.RSAPrivateKey) -> None:
        access = self._verify(signing_key, _token(signing_key, self.AUDIENCE, scope="sic:deploy sic:status"))
        assert access is not None
        assert access.scopes == ["sic:deploy", "sic:status"]  # type: ignore[attr-defined]
        assert access.client_id == "chat-sic"  # type: ignore[attr-defined]
        assert access.resource == self.AUDIENCE  # type: ignore[attr-defined]

    @pytest.mark.parametrize(
        "kwargs",
        [
            {"expires_in": -120},                       # expired (beyond the leeway)
            {"issuer": "https://attacker.example"},     # another issuer
        ],
    )
    def test_rejected_claims(self, signing_key: rsa.RSAPrivateKey, kwargs: dict) -> None:
        assert self._verify(signing_key, _token(signing_key, self.AUDIENCE, **kwargs)) is None

    def test_token_for_another_resource_is_rejected(self, signing_key: rsa.RSAPrivateKey) -> None:
        assert self._verify(signing_key, _token(signing_key, "https://other-api.test")) is None

    def test_token_signed_by_another_key_is_rejected(self, signing_key: rsa.RSAPrivateKey) -> None:
        other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        assert self._verify(signing_key, _token(other, self.AUDIENCE)) is None

    def test_garbage_is_rejected(self, signing_key: rsa.RSAPrivateKey) -> None:
        assert self._verify(signing_key, "not-a-jwt") is None


def test_auth_is_off_unless_configured(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("MCP_AUTH_ISSUER", raising=False)
    assert auth_from_env() == (None, None)


def test_incomplete_auth_configuration_fails_loudly(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MCP_AUTH_ISSUER", ISSUER)
    monkeypatch.delenv("MCP_AUTH_JWKS_URL", raising=False)
    with pytest.raises(ValueError, match="MCP_AUTH_JWKS_URL"):
        auth_from_env()


# ---------------------------------------------------------------------------
# Transports
# ---------------------------------------------------------------------------

def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def test_stdio_gateway_serves_the_same_catalog() -> None:
    gateway = create_tool_gateway("stdio")
    try:
        assert gateway.transport == "stdio"
        assert gateway.tool_definitions == TOOL_DEFINITIONS
        # Validation happens in the server process and comes back as a usable error.
        result = gateway.tool_registry["deploy_database"](db_type="postgres")
        assert "validation" in result["error"]
    finally:
        gateway.close()


def test_unknown_transport_is_rejected() -> None:
    with pytest.raises(ValueError, match="MCP_TRANSPORT"):
        create_tool_gateway("carrier-pigeon")


@pytest.fixture(scope="module")
def jwks_url(signing_key: rsa.RSAPrivateKey) -> Iterator[str]:
    jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(signing_key.public_key()))
    body = json.dumps({"keys": [{**jwk, "kid": "test-key", "use": "sig", "alg": "RS256"}]}).encode()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # http.server API name
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args: object) -> None:
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}/jwks"
    server.shutdown()


@pytest.fixture(scope="module")
def http_server(jwks_url: str) -> Iterator[str]:
    port = _free_port()
    url = f"http://127.0.0.1:{port}/mcp"
    env = {**os.environ, "PYTHONPATH": str(ROOT), "MCP_AUTH_ISSUER": ISSUER, "MCP_AUTH_JWKS_URL": jwks_url,
           "MCP_RESOURCE_URL": url, "MCP_AUTH_SCOPES": "sic:deploy"}
    process = subprocess.Popen(
        [sys.executable, "-m", "app.agent_layer.mcp_server", "--http", "--port", str(port)],
        cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(100):
            try:
                socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
                break
            except OSError:
                time.sleep(0.1)
        else:
            pytest.fail("MCP HTTP server did not start")
        yield url
    finally:
        process.terminate()
        process.wait(timeout=10)


_INITIALIZE: dict[str, Any] = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}}}
_HEADERS = {"Accept": "application/json, text/event-stream"}


def test_http_without_token_is_unauthorized(http_server: str) -> None:
    response = requests.post(http_server, json=_INITIALIZE, headers=_HEADERS, timeout=10)
    assert response.status_code == 401
    # RFC 9728: the client is told where to find the authorization server.
    assert "resource_metadata" in response.headers.get("WWW-Authenticate", "")


def test_http_token_without_required_scope_is_forbidden(http_server: str, signing_key: rsa.RSAPrivateKey) -> None:
    token = _token(signing_key, http_server, scope="profile")
    response = requests.post(http_server, json=_INITIALIZE, timeout=10,
                             headers={**_HEADERS, "Authorization": f"Bearer {token}"})
    assert response.status_code == 403


def test_http_token_for_another_audience_is_unauthorized(http_server: str, signing_key: rsa.RSAPrivateKey) -> None:
    token = _token(signing_key, "https://other-api.test")
    response = requests.post(http_server, json=_INITIALIZE, timeout=10,
                             headers={**_HEADERS, "Authorization": f"Bearer {token}"})
    assert response.status_code == 401


def test_http_gateway_with_valid_token(http_server: str, signing_key: rsa.RSAPrivateKey,
                                       monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MCP_SERVER_URL", http_server)
    monkeypatch.setenv("MCP_AUTH_TOKEN", _token(signing_key, http_server))
    gateway = create_tool_gateway("http")
    try:
        assert gateway.endpoint == http_server
        assert gateway.tool_definitions == TOOL_DEFINITIONS
    finally:
        gateway.close()
