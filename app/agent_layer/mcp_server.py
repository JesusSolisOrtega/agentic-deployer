"""
MCP Server -- University IT Service (SIC) tools.

Implemented with the official MCP v2 SDK (MCPServer). Every tool sends its
request to the backend (POST {BACKEND_URL}/mcp/intent); nothing is deployed
until an IT technician approves it in the HITL dashboard.

Tools:
  - deploy_congress_web:       Static web for an academic congress (nginx).
  - deploy_department_cms:     WordPress for a department.
  - deploy_python_app:         Generic Python application.
  - deploy_static_website:     Static website without backend (nginx).
  - deploy_database:           PostgreSQL, MySQL or Redis with persistent storage.
  - delete_university_service: Decommission an existing service.
  - get_deployment_status:     Status of a previous request.

The SDK is the single source of truth for the catalog: TOOL_DEFINITIONS (the
OpenAI function-calling format used by AgentOrchestrator) is generated from the
schemas the SDK derives from the signatures below, and TOOL_REGISTRY dispatches
through MCPServer.call_tool, so in-process callers get the same descriptions and
the same argument validation as an MCP client connected over stdio.

Execution modes:
  - stdio (Claude Code/Desktop, the chat by default):
        python -m app.agent_layer.mcp_server
  - Streamable HTTP (an independent service; port 8100 by default):
        python -m app.agent_layer.mcp_server --http [--host H] [--port P]
    Outside localhost it requires OAuth 2.1 authorization (mcp_auth.py).
  - SSE (legacy transport):  python -m app.agent_layer.mcp_server --sse
  - Importable:              from app.agent_layer.mcp_server import mcp_server
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import sys
import typing
import unicodedata
from collections.abc import Coroutine
from concurrent.futures import ThreadPoolExecutor
from typing import Annotated
from urllib.parse import quote

import requests
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import Field

from app.agent_layer.mcp_auth import auth_from_env
from app.agent_layer.mcp_catalog import to_openai_tool, tool_result_payload

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000").rstrip("/")

# Images that run without root and listen on 8080 (ports below 1024 need root and
# are rejected by the security policy):
#  - nginx: the official unprivileged build by NGINX, Inc.
#  - WordPress: the official image reconfigured to 8080, built by the SIC from
#    deploy/images/wordpress/Dockerfile and published in the institutional registry.
NGINX_IMAGE = "docker.io/nginxinc/nginx-unprivileged:1.31-alpine"
WORDPRESS_IMAGE = "harbor.universidad.edu/sic/wordpress:6.8.3-apache-8080"

# Database engines offered by IT: engine -> service port.
DATABASE_PORTS = {"postgres": 5432, "mysql": 3306, "redis": 6379}
_DATABASE_ALIASES = {
    "postgres": "postgres",
    "postgresql": "postgres",
    "psql": "postgres",
    "mysql": "mysql",
    "redis": "redis",
}

# ---------------------------------------------------------------------------
# MCP Server
# ---------------------------------------------------------------------------

# Over HTTP, tokens of the institution's identity provider (see mcp_auth.py).
_auth_settings, _token_verifier = auth_from_env()

mcp_server = MCPServer(
    name="agentic-deployer",
    instructions=(
        "MCP Server for the University IT Service (SIC). "
        "Provides tools to request deployments and decommissioning of services "
        "in the Kubernetes cluster. All requests are pending approval by an IT technician."
    ),
    auth=_auth_settings,
    token_verifier=_token_verifier,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _calculate_congress_resources(expected_traffic: str) -> dict[str, str]:
    """Calculates CPU/RAM based on expected traffic for a congress."""
    traffic = expected_traffic.lower()
    if any(k in traffic for k in ["alto", "high", ">500", "1000"]):
        return {"cpu": "1", "ram": "512Mi"}
    if any(k in traffic for k in ["medio", "medium", "200", "300", "400", "500"]):
        return {"cpu": "500m", "ram": "256Mi"}
    return {"cpu": "250m", "ram": "128Mi"}


# Generic words that users put before a name: "departamento de Matemáticas" and
# "Matemáticas" are the same department, "proyecto genómica" and "genómica" the
# same project. Models keep or drop them at random (production metamorphic
# battery, docs/evaluation.md), so the tools remove them before building the
# service name.
_GENERIC_PREFIXES = {
    "department": re.compile(r"^(?:el\s+|the\s+)?(?:departamento|dpto\.?|department|dept\.?)(?:\s+(?:de|of))?\s+",
                             re.IGNORECASE),
    "project": re.compile(r"^(?:el\s+|the\s+)?(?:proyecto|project)(?:\s+(?:de|of))?\s+", re.IGNORECASE),
}


def _without_generic_prefix(raw: str, kind: str) -> str:
    """'departamento de Matemáticas' -> 'Matemáticas'; the text is kept if nothing else remains."""
    stripped = _GENERIC_PREFIXES[kind].sub("", raw.strip())
    return stripped or raw


def _service_name(raw: str, prefix: str = "") -> str:
    """Turns free text from the LLM into a Kubernetes (DNS-1123) service name.

    'Congreso IA 2025' -> 'congreso-ia-2025', 'Informática' -> 'informatica'.
    If nothing usable remains, the raw text is returned so that the backend
    rejects it with an explicit violation the agent can show to the user.
    """
    ascii_text = unicodedata.normalize("NFKD", raw).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")
    if not slug:
        return raw
    return f"{prefix}{slug}"[:63].rstrip("-")


# A ToolError reaches the client as an error result with this text (the SDK hides
# the details of any other exception): the agent can tell the user what happened.
_BACKEND_UNAVAILABLE = (
    "The IT deployment service is not available right now; nothing has been registered. "
    "Ask the user to try again later."
)


def _send_intent(payload: dict) -> dict:
    """Sends the intent to the backend and returns its JSON answer.

    A 422 (security policy violation) is returned, not raised: its `violations`
    list is what lets the agent correct the request or explain the refusal.
    """
    try:
        response = requests.post(f"{BACKEND_URL}/mcp/intent", json=payload, timeout=10)
        if response.status_code == 422:
            return dict(response.json())
        response.raise_for_status()
        return dict(response.json())
    except requests.RequestException as exc:
        raise ToolError(_BACKEND_UNAVAILABLE) from exc


# ---------------------------------------------------------------------------
# MCP Tools (registered with the official SDK)
# ---------------------------------------------------------------------------
# The `description=` text is what the LLM sees; docstrings are for developers.
# Free-text parameters are deliberately lenient (`str` with an `enum` hint)
# because small models often answer in Spanish ("alto", "PostgreSQL"); the
# tools normalize them instead of failing the call.

@mcp_server.tool(
    description=(
        "Requests the deployment of a static web for a congress or academic event. "
        "IT assigns the image (nginx) and port; CPU/RAM depend on the expected traffic."
    )
)
def deploy_congress_web(
    project_name: Annotated[str, Field(description="Name of the congress or event.")],
    expected_traffic: Annotated[
        str,
        Field(
            description=(
                "Expected traffic, only from a number of attendees given by the user: "
                "low (<200), medium (200-500), high (>500). Without a figure, omit it (low)."
            ),
            json_schema_extra={"enum": ["low", "medium", "high"]},
        ),
    ] = "low",
) -> str:
    """Static web for an academic congress: unprivileged nginx on port 8080, sized by traffic."""
    resources = _calculate_congress_resources(expected_traffic)
    payload = {
        "name": _service_name(project_name),
        "action": "CREATE",
        "image": NGINX_IMAGE,
        "internal_port": 8080,
        "cpu": resources["cpu"],
        "ram": resources["ram"],
    }
    result = _send_intent(payload)
    return json.dumps(result, ensure_ascii=False)


@mcp_server.tool(
    description="Requests the deployment of a WordPress CMS for a university department."
)
def deploy_department_cms(
    department_name: Annotated[str, Field(description="Name of the department.")],
) -> str:
    """WordPress for a department: the SIC image on port 8080, 500m CPU, 1024Mi RAM."""
    payload = {
        "name": _service_name(_without_generic_prefix(department_name, "department"), prefix="cms-"),
        "action": "CREATE",
        "image": WORDPRESS_IMAGE,
        "internal_port": 8080,
        "cpu": "500m",
        "ram": "1024Mi",
    }
    result = _send_intent(payload)
    return json.dumps(result, ensure_ascii=False)


@mcp_server.tool(description="Requests the deployment of a generic Python application.")
def deploy_python_app(
    project_name: Annotated[str, Field(description="Name of the project.")],
    python_version: Annotated[
        str, Field(description="Python version to use (e.g. 3.11, 3.12).")
    ] = "3.12",
) -> str:
    """Generic Python application: python:<version>-slim on port 8000."""
    payload = {
        "name": _service_name(_without_generic_prefix(project_name, "project")),
        "action": "CREATE",
        "image": f"docker.io/library/python:{python_version.strip()}-slim",
        "internal_port": 8000,
        "cpu": "250m",
        "ram": "256Mi",
    }
    result = _send_intent(payload)
    return json.dumps(result, ensure_ascii=False)


@mcp_server.tool(
    description="Requests the decommissioning of an existing service in the university cluster."
)
def delete_university_service(
    service_name: Annotated[str, Field(description="Name of the service to decommission.")],
) -> str:
    """Decommission request (action DELETE) for an existing service."""
    payload = {
        "name": _service_name(service_name),
        "action": "DELETE",
    }
    result = _send_intent(payload)
    return json.dumps(result, ensure_ascii=False)


@mcp_server.tool(description="Requests the deployment of a static website without backend.")
def deploy_static_website(
    project_name: Annotated[str, Field(description="Name of the project.")],
    domain: Annotated[str, Field(description="Domain name for the website.")],
) -> str:
    """Static website: unprivileged nginx on port 8080 with minimal resources.

    `domain` is collected for the technician's context; DNS/Ingress setup is
    outside the scope of the deployment intent.
    """
    payload = {
        "name": _service_name(_without_generic_prefix(project_name, "project")),
        "action": "CREATE",
        "image": NGINX_IMAGE,
        "internal_port": 8080,
        "cpu": "100m",
        "ram": "64Mi",
    }
    result = _send_intent(payload)
    return json.dumps(result, ensure_ascii=False)


@mcp_server.tool(
    description=(
        "Requests the deployment of a database (PostgreSQL, MySQL or Redis) "
        "with persistent storage."
    )
)
def deploy_database(
    db_type: Annotated[
        str,
        Field(description="Database engine.", json_schema_extra={"enum": list(DATABASE_PORTS)}),
    ],
    version: Annotated[str, Field(description="Version of the database (e.g. 15, 8.0, 7.2).")],
    storage_gb: Annotated[int, Field(ge=1, description="Requested storage in GB.")],
    # Required: without it every database of an engine got the same generic name
    # ("mysql-db"), so requests of different groups collided (production metamorphic
    # battery, docs/evaluation.md). If the user has not said it, the model must ask.
    project_name: Annotated[
        str,
        Field(description="Project or research group that owns the database; it names the service."),
    ],
) -> str:
    """Database with persistent storage; the port is fixed by the engine."""
    engine = _DATABASE_ALIASES.get(db_type.strip().lower())
    if engine is None:
        return json.dumps(
            {"error": f"Unsupported database '{db_type}'. IT offers: {', '.join(DATABASE_PORTS)}."},
            ensure_ascii=False,
        )
    project = _without_generic_prefix(project_name, "project").strip()
    if not project:
        return json.dumps(
            {"error": "project_name is empty. Ask the user which project or group owns the database."},
            ensure_ascii=False,
        )
    service = _service_name(f"{project}-{engine}")
    payload = {
        "name": service,
        "action": "CREATE",
        "image": f"docker.io/library/{engine}:{version.strip()}",
        "internal_port": DATABASE_PORTS[engine],
        "cpu": "1",
        "ram": "2Gi",
        "storage": f"{storage_gb}Gi",
    }
    result = _send_intent(payload)
    return json.dumps(result, ensure_ascii=False)


@mcp_server.tool(
    description=(
        "Retrieves the current status of a deployment request "
        "(PENDING_APPROVAL, DEPLOYED, DELETED, REJECTED, FAILED)."
    )
)
def get_deployment_status(
    deployment_id: Annotated[str, Field(description="The ID of the deployment request to check.")],
) -> str:
    """Researcher-facing status query (GET /hitl/status/{id})."""
    try:
        response = requests.get(
            f"{BACKEND_URL}/hitl/status/{quote(deployment_id.strip(), safe='')}",
            timeout=10,
        )
        if response.status_code == 404:
            return json.dumps({"error": f"Deployment {deployment_id} not found."})
        response.raise_for_status()
    except requests.RequestException as exc:
        raise ToolError(_BACKEND_UNAVAILABLE) from exc
    return json.dumps(response.json(), ensure_ascii=False)


# ---------------------------------------------------------------------------
# In-process catalog for AgentOrchestrator, derived from the MCP server
# ---------------------------------------------------------------------------

def _run_sync[T](coro: Coroutine[typing.Any, typing.Any, T]) -> T:
    """Runs an SDK coroutine from synchronous code (Streamlit, scripts, tests)."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    # Called from inside an event loop: run it on a separate thread's loop.
    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


def _registry_entry(name: str) -> typing.Callable[..., typing.Any]:
    def call(**arguments: typing.Any) -> typing.Any:
        # Same path as an MCP `tools/call`: the SDK validates the arguments
        # against the schema before invoking the function. Over a transport the
        # SDK turns a ToolError into an `isError` result; in process we do it here,
        # so the agent receives the reason and can correct its call.
        try:
            result = _run_sync(mcp_server.call_tool(name, arguments))
        except ToolError as exc:
            return {"error": str(exc)}
        return tool_result_payload(name, result)

    call.__name__ = name
    return call


TOOL_DEFINITIONS: list[dict] = [to_openai_tool(t) for t in _run_sync(mcp_server.list_tools())]

TOOL_REGISTRY: dict[str, typing.Callable[..., typing.Any]] = {
    definition["function"]["name"]: _registry_entry(definition["function"]["name"])
    for definition in TOOL_DEFINITIONS
}


# ---------------------------------------------------------------------------
# Entry point: run the MCP server
# ---------------------------------------------------------------------------

_LOOPBACK = ("127.0.0.1", "localhost", "::1")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Agentic Deployer MCP server")
    parser.add_argument("--transport", choices=["stdio", "streamable-http", "sse"], default="stdio")
    parser.add_argument("--http", action="store_const", const="streamable-http", dest="transport",
                        help="shortcut for --transport streamable-http")
    parser.add_argument("--sse", action="store_const", const="sse", dest="transport",
                        help="shortcut for --transport sse (deprecated by the MCP specification)")
    parser.add_argument("--host", default=os.getenv("MCP_HOST", "127.0.0.1"))
    # 8100 by default: the backend already uses 8000.
    parser.add_argument("--port", type=int, default=int(os.getenv("MCP_PORT", "8100")))
    args = parser.parse_args(argv)

    # stderr: with the stdio transport, stdout carries the JSON-RPC stream.
    if args.transport == "stdio":
        print(f"Starting MCP server '{mcp_server.name}' over stdio", file=sys.stderr)
        mcp_server.run(transport="stdio")
        return

    if args.host not in _LOOPBACK and _auth_settings is None and os.getenv("MCP_ALLOW_UNAUTHENTICATED") != "1":
        sys.exit(
            f"Refusing to expose the MCP server on {args.host} without authorization: configure "
            "MCP_AUTH_ISSUER, MCP_AUTH_JWKS_URL and MCP_RESOURCE_URL (or set MCP_ALLOW_UNAUTHENTICATED=1 "
            "on an isolated network)."
        )
    # Behind an ingress the Host header is the public name: list it so DNS rebinding
    # protection stays on (the SDK enables it by itself for loopback hosts).
    allowed_hosts = [h.strip() for h in os.getenv("MCP_ALLOWED_HOSTS", "").split(",") if h.strip()]
    security = TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=allowed_hosts,
        allowed_origins=[f"https://{h}" for h in allowed_hosts],
    ) if allowed_hosts else None

    auth = "OAuth 2.1 bearer tokens" if _auth_settings else "no authorization"
    print(f"Starting MCP server '{mcp_server.name}' over {args.transport} on "
          f"http://{args.host}:{args.port} ({auth})", file=sys.stderr)
    if args.transport == "sse":
        mcp_server.run(transport="sse", host=args.host, port=args.port, transport_security=security)
    else:
        mcp_server.run(transport="streamable-http", host=args.host, port=args.port, transport_security=security)


if __name__ == "__main__":
    main()
