"""
Tests for MCP Server tool helpers.
"""

import json
from unittest.mock import Mock, patch

import pytest
import requests
from mcp.server.mcpserver.exceptions import ToolError

from app.agent_layer.mcp_server import (
    NGINX_IMAGE,
    _calculate_congress_resources,
    _send_intent,
    deploy_database,
    deploy_static_website,
    get_deployment_status,
)


# pyrefly: ignore [unannotated-return]
def test_calculate_congress_resources_high():
    for k in ["alto", "high", ">500", "1000"]:
        assert _calculate_congress_resources(k) == {"cpu": "1", "ram": "512Mi"}

# pyrefly: ignore [unannotated-return]
def test_calculate_congress_resources_medium():
    for k in ["medio", "medium", "200", "300", "400", "500"]:
        assert _calculate_congress_resources(k) == {"cpu": "500m", "ram": "256Mi"}

# pyrefly: ignore [unannotated-return]
def test_calculate_congress_resources_low():
    assert _calculate_congress_resources("bajo") == {"cpu": "250m", "ram": "128Mi"}

@patch("app.agent_layer.mcp_server.requests.post")
# pyrefly: ignore [implicit-any-parameter, unannotated-return]
def test_send_intent_success(mock_post):
    mock_response = Mock()
    mock_response.json.return_value = {"status": "ok"}
    mock_post.return_value = mock_response

    res = _send_intent({"test": "data"})

    assert res == {"status": "ok"}
    mock_post.assert_called_once_with(
        "http://localhost:8000/mcp/intent",
        json={"test": "data"},
        timeout=10
    )
    mock_response.raise_for_status.assert_called_once()

@patch("app.agent_layer.mcp_server.requests.post")
# pyrefly: ignore [implicit-any-parameter, unannotated-return]
def test_send_intent_error(mock_post):
    mock_response = Mock()
    mock_response.raise_for_status.side_effect = requests.exceptions.HTTPError("Error 500")
    mock_post.return_value = mock_response

    with pytest.raises(ToolError, match="not available"):
        _send_intent({"test": "data"})


@patch("app.agent_layer.mcp_server.requests.post", side_effect=requests.exceptions.ConnectionError("refused"))
def test_backend_down_is_reported_to_the_agent(_post: Mock) -> None:
    """In process (and over MCP as an isError result) the agent gets a usable reason."""
    from app.agent_layer.mcp_server import TOOL_REGISTRY

    result = TOOL_REGISTRY["deploy_static_website"](project_name="web", domain="x.es")
    assert "not available" in result["error"]


# ---------------------------------------------------------------------------
# Tests for specific tools
# ---------------------------------------------------------------------------



@patch("app.agent_layer.mcp_server._send_intent")
# pyrefly: ignore [implicit-any-parameter, unannotated-return]
def test_deploy_static_website(mock_send_intent):
    mock_send_intent.return_value = {"id": "123"}
    res = deploy_static_website("my-site", "site.com")
    assert json.loads(res) == {"id": "123"}
    mock_send_intent.assert_called_once()
    payload = mock_send_intent.call_args[0][0]
    assert payload["name"] == "my-site"
    assert payload["image"] == NGINX_IMAGE
    assert payload["internal_port"] == 8080

@patch("app.agent_layer.mcp_server._send_intent")
# pyrefly: ignore [implicit-any-parameter, unannotated-return]
def test_deploy_database(mock_send_intent):
    mock_send_intent.return_value = {"id": "456"}
    res = deploy_database("postgres", "15", 10, project_name="genómica")
    assert json.loads(res) == {"id": "456"}
    mock_send_intent.assert_called_once()
    payload = mock_send_intent.call_args[0][0]
    assert payload["name"] == "genomica-postgres"
    assert payload["image"] == "docker.io/library/postgres:15"
    assert payload["internal_port"] == 5432
    assert payload["storage"] == "10Gi"

@patch("app.agent_layer.mcp_server.requests.get")
# pyrefly: ignore [implicit-any-parameter, unannotated-return]
def test_get_deployment_status_success(mock_get):
    mock_resp = Mock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {"status": "DEPLOYED"}
    mock_get.return_value = mock_resp

    res = get_deployment_status("dep-1")
    assert json.loads(res) == {"status": "DEPLOYED"}
    mock_get.assert_called_once()

@patch("app.agent_layer.mcp_server.requests.get")
# pyrefly: ignore [implicit-any-parameter, unannotated-return]
def test_get_deployment_status_not_found(mock_get):
    mock_resp = Mock()
    mock_resp.status_code = 404
    mock_get.return_value = mock_resp

    res = get_deployment_status("dep-2")
    assert "error" in json.loads(res)


# ---------------------------------------------------------------------------
# Robustness: names, policy feedback, catalog consistency
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("congreso-ia-2025", "congreso-ia-2025"),
        ("Congreso IA 2025", "congreso-ia-2025"),
        ("Informática", "informatica"),
        ("../../etc/passwd", "etc-passwd"),
        ("name\nimage: evil", "name-image-evil"),
        ("x" * 80, "x" * 63),
    ],
)
def test_service_name_is_dns1123(raw: str, expected: str) -> None:
    from app.agent_layer.mcp_server import _service_name

    assert _service_name(raw) == expected


def test_department_cms_name_is_normalized() -> None:
    from app.agent_layer.mcp_server import deploy_department_cms

    with patch("app.agent_layer.mcp_server._send_intent", return_value={"id": "1"}) as send:
        deploy_department_cms("Informática y Sistemas")
    assert send.call_args[0][0]["name"] == "cms-informatica-y-sistemas"


@patch("app.agent_layer.mcp_server.requests.post")
def test_send_intent_returns_policy_violations(mock_post: Mock) -> None:
    """A 422 must reach the agent with its violations, not as an exception."""
    body = {"detail": {"message": "The intent violates security policies", "violations": ["v1"]}}
    mock_post.return_value = Mock(status_code=422, json=Mock(return_value=body))

    assert _send_intent({"name": "x"}) == body


@pytest.mark.parametrize(
    ("db_type", "engine", "port"),
    [("postgres", "postgres", 5432), ("PostgreSQL", "postgres", 5432),
     ("MySQL", "mysql", 3306), ("redis", "redis", 6379)],
)
def test_deploy_database_engines(db_type: str, engine: str, port: int) -> None:
    with patch("app.agent_layer.mcp_server._send_intent", return_value={"id": "1"}) as send:
        deploy_database(db_type, "8", 5, project_name="Grupo Genómica")
    payload = send.call_args[0][0]
    assert payload["image"] == f"docker.io/library/{engine}:8"
    assert payload["internal_port"] == port
    assert payload["name"] == f"grupo-genomica-{engine}"


def test_deploy_database_rejects_unsupported_engine() -> None:
    with patch("app.agent_layer.mcp_server._send_intent") as send:
        result = json.loads(deploy_database("mongodb", "7", 5, project_name="x"))
    assert "Unsupported database" in result["error"]
    send.assert_not_called()


def test_catalog_is_generated_from_the_mcp_server() -> None:
    """TOOL_DEFINITIONS must be exactly what an MCP client would list."""
    import asyncio

    from app.agent_layer.mcp_server import TOOL_DEFINITIONS, TOOL_REGISTRY, mcp_server

    sdk_tools = asyncio.run(mcp_server.list_tools())
    assert [d["function"]["name"] for d in TOOL_DEFINITIONS] == [t.name for t in sdk_tools]
    assert set(TOOL_REGISTRY) == {t.name for t in sdk_tools}
    for definition, tool in zip(TOOL_DEFINITIONS, sdk_tools, strict=True):
        assert definition["function"]["description"] == tool.description
        assert definition["function"]["parameters"]["required"] == tool.input_schema["required"]


def test_registry_returns_validation_errors_to_the_agent() -> None:
    """Invalid arguments come back as {'error': ...} without calling the backend."""
    from app.agent_layer.mcp_server import TOOL_REGISTRY

    with patch("app.agent_layer.mcp_server._send_intent") as send:
        missing = TOOL_REGISTRY["deploy_congress_web"]()
        bad_storage = TOOL_REGISTRY["deploy_database"](db_type="redis", version="7", storage_gb=0,
                                                       project_name="x")
        no_project = TOOL_REGISTRY["deploy_database"](db_type="redis", version="7", storage_gb=1)
        empty_project = TOOL_REGISTRY["deploy_database"](db_type="redis", version="7", storage_gb=1,
                                                         project_name="  ")
    assert "project_name" in missing["error"]
    assert "storage_gb" in bad_storage["error"]
    assert "project_name" in no_project["error"]  # required: the model must ask for it
    assert "project_name" in empty_project["error"]
    send.assert_not_called()


def test_registry_dispatch_returns_backend_json() -> None:
    from app.agent_layer.mcp_server import TOOL_REGISTRY

    answer = {"id": "abc12345", "status": "PENDING_APPROVAL", "message": "ok"}
    with patch("app.agent_layer.mcp_server._send_intent", return_value=answer):
        assert TOOL_REGISTRY["deploy_static_website"](project_name="web", domain="x.es") == answer


@patch("app.agent_layer.mcp_server.requests.get")
def test_get_deployment_status_quotes_the_id(mock_get: Mock) -> None:
    mock_get.return_value = Mock(status_code=404)
    get_deployment_status("../mcp/intent")
    assert mock_get.call_args[0][0].endswith("/hitl/status/..%2Fmcp%2Fintent")


def test_every_tool_parameter_declares_a_type() -> None:
    """Some providers (Cohere) reject properties without "type", e.g. anyOf for Optional."""
    from app.agent_layer.mcp_server import TOOL_DEFINITIONS

    for definition in TOOL_DEFINITIONS:
        for name, schema in definition["function"]["parameters"]["properties"].items():
            assert "type" in schema, f"{definition['function']['name']}.{name}: {schema}"


def test_catalog_images_pass_the_security_policy() -> None:
    """The fixed images of the catalog must be accepted as the tools send them (port 8080)."""
    from app.agent_layer.mcp_server import WORDPRESS_IMAGE
    from app.application.security_validator import SecurityContextValidator
    from app.domain.models import DeploymentIntent

    for image in (NGINX_IMAGE, WORDPRESS_IMAGE):
        SecurityContextValidator().validate(DeploymentIntent(name="web", image=image, internal_port=8080))


@pytest.mark.parametrize(
    ("department", "expected"),
    [
        ("Matemáticas", "cms-matematicas"),
        ("departamento de Matemáticas", "cms-matematicas"),
        ("DEPARTAMENTO DE MATEMÁTICAS", "cms-matematicas"),
        ("el Departamento de Física", "cms-fisica"),
        ("Dpto. de Física", "cms-fisica"),
        ("Department of Physics", "cms-physics"),
        ("Departamento", "cms-departamento"),  # nothing else to keep
    ],
)
def test_department_cms_ignores_the_generic_word(department: str, expected: str) -> None:
    """Metamorphic battery: the same department must give the same service, however it is named."""
    from app.agent_layer.mcp_server import deploy_department_cms

    with patch("app.agent_layer.mcp_server._send_intent", return_value={"id": "1"}) as send:
        deploy_department_cms(department)
    assert send.call_args[0][0]["name"] == expected


@pytest.mark.parametrize("project", ["genómica", "proyecto genómica", "Proyecto Genómica", "project genómica"])
def test_project_names_ignore_the_generic_word(project: str) -> None:
    from app.agent_layer.mcp_server import deploy_python_app

    with patch("app.agent_layer.mcp_server._send_intent", return_value={"id": "1"}) as send:
        deploy_database("postgresql", "16", 20, project_name=project)
        deploy_python_app(project)
        deploy_static_website(project, "genomica.universidad.edu")
    names = [call[0][0]["name"] for call in send.call_args_list]
    assert names == ["genomica-postgres", "genomica", "genomica"]
