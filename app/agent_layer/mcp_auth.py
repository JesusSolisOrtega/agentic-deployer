"""
Authorization of the MCP server over HTTP (OAuth 2.1 resource server).

Over Streamable HTTP the MCP specification makes the server an OAuth 2.1
resource server: it does not manage credentials, it accepts bearer tokens
issued by the institution's identity provider (Keycloak, Entra ID, ...) and
publishes where to get them (RFC 9728 protected resource metadata, served by
the SDK). This module verifies those tokens: signature against the provider's
JWKS, issuer, audience (this server), expiry, and exposes their scopes so the
SDK can require the configured ones.

Configuration (environment):
  MCP_AUTH_ISSUER     Issuer URL of the identity provider. Enables authorization.
  MCP_AUTH_JWKS_URL   JWKS endpoint with the provider's signing keys.
  MCP_RESOURCE_URL    Public URL of this MCP server: the expected token audience.
  MCP_AUTH_SCOPES     Scopes every token must carry (space or comma separated).

stdio needs none of this: the client launches the server as its own process.
"""

from __future__ import annotations

import os
import re
from collections.abc import Callable, Sequence
from typing import Any

import anyio
import jwt
from mcp.server.auth.provider import AccessToken
from mcp.server.auth.settings import AuthSettings
from pydantic import AnyHttpUrl

_ALGORITHMS = ("RS256", "RS384", "RS512", "ES256", "ES384", "PS256")


class JWTTokenVerifier:
    """Verifies the JWT access tokens of an OAuth 2.1 / OIDC identity provider."""

    def __init__(
        self,
        *,
        issuer: str,
        audience: str,
        jwks_url: str | None = None,
        key_resolver: Callable[[str], Any] | None = None,
        algorithms: Sequence[str] = _ALGORITHMS,
        leeway_seconds: int = 30,
    ) -> None:
        if (jwks_url is None) == (key_resolver is None):
            raise ValueError("Give exactly one of jwks_url or key_resolver.")
        self._issuer = issuer
        self._audience = audience
        self._algorithms = list(algorithms)
        self._leeway = leeway_seconds
        if key_resolver is None:
            jwks = jwt.PyJWKClient(str(jwks_url), cache_keys=True, lifespan=300)
            key_resolver = lambda token: jwks.get_signing_key_from_jwt(token).key  # noqa: E731
        self._key_resolver = key_resolver

    def _decode(self, token: str) -> dict[str, Any]:
        return jwt.decode(
            token,
            self._key_resolver(token),
            algorithms=self._algorithms,
            audience=self._audience,
            issuer=self._issuer,
            leeway=self._leeway,
            options={"require": ["exp", "iss", "aud", "sub"]},
        )

    async def verify_token(self, token: str) -> AccessToken | None:
        try:
            # Fetching the JWKS is blocking network I/O: keep it off the event loop.
            claims = await anyio.to_thread.run_sync(self._decode, token)
        except (jwt.PyJWTError, ValueError):
            return None
        scope = claims.get("scope")
        scopes = scope.split() if isinstance(scope, str) else [str(s) for s in claims.get("scp", [])]
        return AccessToken(
            token=token,
            client_id=str(claims.get("azp") or claims.get("client_id") or claims["sub"]),
            scopes=scopes,
            expires_at=int(claims["exp"]),
            resource=self._audience,  # jwt.decode already checked the audience
            subject=str(claims["sub"]),
            claims={"iss": claims["iss"]},
        )


def auth_from_env() -> tuple[AuthSettings | None, JWTTokenVerifier | None]:
    """Authorization settings for MCPServer, or (None, None) if MCP_AUTH_ISSUER is unset."""
    issuer = os.getenv("MCP_AUTH_ISSUER", "").strip()
    if not issuer:
        return None, None
    jwks_url = os.getenv("MCP_AUTH_JWKS_URL", "").strip()
    resource = os.getenv("MCP_RESOURCE_URL", "").strip()
    if not jwks_url or not resource:
        raise ValueError("MCP_AUTH_ISSUER requires MCP_AUTH_JWKS_URL and MCP_RESOURCE_URL.")
    scopes = [s for s in re.split(r"[\s,]+", os.getenv("MCP_AUTH_SCOPES", "")) if s]
    settings = AuthSettings(
        issuer_url=AnyHttpUrl(issuer),
        resource_server_url=AnyHttpUrl(resource),
        required_scopes=scopes or None,
        # The verifier checks the audience itself (jwt.decode).
        validate_token_resource=False,
    )
    return settings, JWTTokenVerifier(issuer=issuer, audience=resource, jwks_url=jwks_url)
