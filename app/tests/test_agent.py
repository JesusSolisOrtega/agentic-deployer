"""
LLM Agent and MCP tools test suite.

Includes:
  - Unit tests for calculate_optimal_resources (boundary values).
  - Integration tests with LLM Mock (tool calling simulation).
"""

from __future__ import annotations

import json
from typing import ClassVar
from unittest.mock import MagicMock, patch

import pytest

from app.agent_layer.agent import AgentOrchestrator, AgentResponse, LLMClient, ToolCall
from app.agent_layer.mcp_server import (
    TOOL_REGISTRY as MCP_TOOL_REGISTRY,
)
from app.agent_layer.mcp_server import (
    _calculate_congress_resources,
    delete_university_service,
    deploy_congress_web,
    deploy_department_cms,
)
from app.agent_layer.tools import (
    TOOL_DEFINITIONS,
    TOOL_REGISTRY,
    calculate_optimal_resources,
)

# ===========================================================================
# UNIT TEST: calculate_optimal_resources
# ===========================================================================

class TestCalculateOptimalResources:
    """Verifies the pure function for resource calculation at boundaries."""

    @pytest.mark.parametrize(
        ("users", "expected_cpu", "expected_ram", "expected_tier"),
        [
            # Lower bound: values ≤ 0
            (-1, "100m", "64Mi", "mínimo"),
            (0, "100m", "64Mi", "mínimo"),
            # Basic tier: 1-100
            (1, "250m", "128Mi", "básico"),
            (100, "250m", "128Mi", "básico"),
            # Standard tier: 101-1000
            (101, "500m", "256Mi", "estándar"),
            (1000, "500m", "256Mi", "estándar"),
            # High tier: 1001-10000
            (1001, "1", "512Mi", "alto"),
            (10000, "1", "512Mi", "alto"),
            # Enterprise tier: >10000
            (10001, "2", "1Gi", "enterprise"),
            (100000, "2", "1Gi", "enterprise"),
        ],
        ids=[
            "negative", "zero",
            "min_basic", "max_basic",
            "min_standard", "max_standard",
            "min_high", "max_high",
            "min_enterprise", "large_scale",
        ],
    )
    def test_boundary_values(
        self,
        users: int,
        expected_cpu: str,
        expected_ram: str,
        expected_tier: str,
    ) -> None:
        """Verifies that each boundary returns the correct tier."""
        result = calculate_optimal_resources(users)

        assert result["cpu"] == expected_cpu
        assert result["ram"] == expected_ram
        assert result["tier"] == expected_tier

    def test_return_type_is_dict_with_required_keys(self) -> None:
        """Verifies that it always returns a dict with cpu, ram and tier."""
        result = calculate_optimal_resources(500)

        assert isinstance(result, dict)
        assert {"cpu", "ram", "tier"} <= set(result.keys())


# ===========================================================================
# INTEGRATION / MOCK TEST: LLM Flow Simulation → Tool Call
# ===========================================================================

class TestAgentOrchestrator:
    """
    Integration tests simulating a complete conversation.

    Mocks the LLM so it returns a Tool Call directly
    without needing an API key. Validates that the orchestrator:
      1. Captures the LLM intent.
      2. Invokes the correct tool.
      3. Returns the formatted result to the user.
    """

    def _build_orchestrator(self, mock_llm: LLMClient) -> AgentOrchestrator:
        """Creates an orchestrator with the injected mock LLM."""
        return AgentOrchestrator(
            llm=mock_llm,
            tool_registry=TOOL_REGISTRY,
            tool_definitions=TOOL_DEFINITIONS,
        )

    def test_llm_tool_call_triggers_deployment(self) -> None:
        """
        Simulates the LLM responding with a tool call to format_deployment_intent.
        Verifies that the backend receives the correct JSON and the user
        gets confirmation.
        """
        mock_llm = MagicMock(spec=LLMClient)

        # Response 1: LLM decides to deploy (tool call)
        # Response 2: LLM summarizes after tool result
        mock_llm.chat.side_effect = [
            AgentResponse(
                content=None,
                tool_calls=[
                    ToolCall(
                        id="call_test_001",
                        name="format_deployment_intent",
                        arguments={
                            "name": "nginx-marketing",
                            "image": "nginx:1.25.3",
                            "internal_port": 8080,
                            "cpu": "250m",
                            "ram": "128Mi",
                        },
                    ),
                ],
            ),
            AgentResponse(
                content="✅ Request sent. ID: abc12345. Pending approval.",
            ),
        ]

        # Mock the HTTP request to the backend
        with patch("app.agent_layer.tools.requests.post") as mock_post:
            mock_response = MagicMock()
            mock_response.json.return_value = {
                "id": "abc12345",
                "status": "PENDING_APPROVAL",
                "message": "Intent registered.",
            }
            mock_response.raise_for_status = MagicMock()
            mock_post.return_value = mock_response

            orchestrator = self._build_orchestrator(mock_llm)
            response, history = orchestrator.run(
                "Deploy nginx on port 8080",
                [],
            )

        # ── Assertions ────────────────────────────────────────────────
        # 1. The backend received the request
        mock_post.assert_called_once()
        call_kwargs = mock_post.call_args
        sent_json = call_kwargs.kwargs.get("json") or call_kwargs[1].get("json")
        assert sent_json["name"] == "nginx-marketing"
        assert sent_json["image"] == "nginx:1.25.3"
        assert sent_json["internal_port"] == 8080

        # 2. The user receives confirmation
        assert "abc12345" in response

        # 3. The history contains the full flow
        roles = [m["role"] for m in history]
        assert roles == ["user", "assistant", "tool", "assistant"]

    def test_llm_resource_calculation_then_deploy(self) -> None:
        """
        Simulates a flow of 2 chained tool calls:
        1st calculate_optimal_resources → 2nd format_deployment_intent.
        """
        mock_llm = MagicMock(spec=LLMClient)
        mock_llm.chat.side_effect = [
            # Step 1: LLM asks to calculate resources
            AgentResponse(
                content=None,
                tool_calls=[
                    ToolCall(
                        id="call_res",
                        name="calculate_optimal_resources",
                        arguments={"users": 500},
                    ),
                ],
            ),
            # Step 2: After receiving resources, LLM asks to deploy
            AgentResponse(
                content="Resources calculated. Sending request...",
                tool_calls=[
                    ToolCall(
                        id="call_deploy",
                        name="format_deployment_intent",
                        arguments={
                            "name": "sales-api",
                            "image": "python:3.12-slim",
                            "internal_port": 5000,
                            "cpu": "500m",
                            "ram": "256Mi",
                        },
                    ),
                ],
            ),
            # Step 3: Final summary
            AgentResponse(content="✅ Deployment sent for review."),
        ]

        with patch("app.agent_layer.tools.requests.post") as mock_post:
            mock_response = MagicMock()
            mock_response.json.return_value = {
                "id": "xyz789",
                "status": "PENDING_APPROVAL",
                "message": "Intent registered.",
            }
            mock_response.raise_for_status = MagicMock()
            mock_post.return_value = mock_response

            orchestrator = self._build_orchestrator(mock_llm)
            _response, history = orchestrator.run(
                "I need to deploy sales-api for 500 users",
                [],
            )

        # calculate_optimal_resources was executed (pure function, no mock)
        tool_results = [
            m for m in history if m.get("role") == "tool"
        ]
        assert len(tool_results) == 2

        # First result: resource calculation
        res_result = json.loads(tool_results[0]["content"])
        assert res_result["tier"] == "estándar"
        assert res_result["cpu"] == "500m"

        # Second result: deployment
        deploy_result = json.loads(tool_results[1]["content"])
        assert deploy_result["id"] == "xyz789"

    def test_unknown_tool_returns_error(self) -> None:
        """If the LLM invokes a non-existent tool, it handles without crash."""
        mock_llm = MagicMock(spec=LLMClient)
        mock_llm.chat.side_effect = [
            AgentResponse(
                tool_calls=[
                    ToolCall(id="call_bad", name="ghost_tool", arguments={}),
                ],
            ),
            AgentResponse(content="Could not execute the tool."),
        ]

        orchestrator = self._build_orchestrator(mock_llm)
        _response, history = orchestrator.run("Do something weird", [])

        # The error is logged in the history
        tool_msg = next(m for m in history if m.get("role") == "tool")
        result = json.loads(tool_msg["content"])
        assert "error" in result

    def test_tool_execution_exception_handled(self) -> None:
        """If the tool raises an exception, it is caught and returns a dict with 'error'."""
        mock_llm = MagicMock(spec=LLMClient)
        mock_llm.chat.return_value = AgentResponse(
            tool_calls=[ToolCall(id="1", name="failing_tool", arguments={})],
        )

        def _failing_tool():
            raise RuntimeError("Database not available")

        orchestrator = AgentOrchestrator(
            llm=mock_llm,
            tool_registry={"failing_tool": _failing_tool},
            tool_definitions=[],
        )

        _response, history = orchestrator.run("Make it fail", [])

        tool_msg = next(m for m in history if m.get("role") == "tool")
        result = json.loads(tool_msg["content"])
        assert "Database not available" in result.get("error", "")

    def test_max_iterations_prevents_infinite_loop(self) -> None:
        """The orchestrator stops after max_iterations even if LLM keeps asking for tools."""
        mock_llm = MagicMock(spec=LLMClient)
        # LLM always returns a tool call → potential infinite loop
        mock_llm.chat.return_value = AgentResponse(
            tool_calls=[
                ToolCall(
                    id="call_loop",
                    name="calculate_optimal_resources",
                    arguments={"users": 10},
                ),
            ],
        )

        orchestrator = self._build_orchestrator(mock_llm)
        response, history = orchestrator.run("loop", [], max_iterations=3)

        # Stopped and returned fallback
        assert "limit" in response.lower()
        # Exactly 3 iterations of tool calls
        tool_msgs = [m for m in history if m.get("role") == "tool"]
        assert len(tool_msgs) == 3


# ===========================================================================
# UNIT TEST: _calculate_congress_resources
# ===========================================================================

class TestCalculateCongressResources:
    """Verifies the resource calculation based on traffic."""

    @pytest.mark.parametrize(
        ("traffic", "expected_cpu", "expected_ram"),
        [
            ("bajo", "250m", "128Mi"),
            ("medio", "500m", "256Mi"),
            ("alto", "1", "512Mi"),
            ("high", "1", "512Mi"),
            ("unknown", "250m", "128Mi"),
            (">500 usuarios", "1", "512Mi"),
        ],
        ids=["low", "medium", "high", "high_en", "unknown", "numeric"],
    )
    def test_traffic_tiers(
        self, traffic: str, expected_cpu: str, expected_ram: str,
    ) -> None:
        result = _calculate_congress_resources(traffic)
        assert result["cpu"] == expected_cpu
        assert result["ram"] == expected_ram


# ===========================================================================
# INTEGRATION TESTS: MCP Tools with HTTP Mock
# ===========================================================================

class TestMCPTools:
    """Verifies that each tool sends the correct JSON to the backend."""

    def test_deploy_congress_web_sends_correct_payload(self) -> None:
        with patch("app.agent_layer.mcp_server.requests.post") as mock_post:
            mock_resp = MagicMock()
            mock_resp.json.return_value = {
                "id": "abc123", "status": "PENDING_APPROVAL",
                "message": "OK",
            }
            mock_resp.raise_for_status = MagicMock()
            mock_post.return_value = mock_resp

            result = deploy_congress_web("ai-congress-2025", "alto")

        sent = mock_post.call_args.kwargs.get("json") or mock_post.call_args[1]["json"]
        assert sent["name"] == "ai-congress-2025"
        assert sent["action"] == "CREATE"
        assert sent["image"] == "docker.io/nginxinc/nginx-unprivileged:1.31-alpine"
        assert sent["internal_port"] == 8080
        assert sent["cpu"] == "1"
        assert json.loads(result)["id"] == "abc123"

    def test_deploy_department_cms_sends_correct_payload(self) -> None:
        with patch("app.agent_layer.mcp_server.requests.post") as mock_post:
            mock_resp = MagicMock()
            mock_resp.json.return_value = {
                "id": "def456", "status": "PENDING_APPROVAL",
                "message": "OK",
            }
            mock_resp.raise_for_status = MagicMock()
            mock_post.return_value = mock_resp

            result = deploy_department_cms("computer-science")

        sent = mock_post.call_args.kwargs.get("json") or mock_post.call_args[1]["json"]
        assert sent["name"] == "cms-computer-science"
        assert sent["action"] == "CREATE"
        assert sent["image"] == "harbor.universidad.edu/sic/wordpress:6.8.3-apache-8080"
        assert sent["cpu"] == "500m"
        assert sent["ram"] == "1024Mi"
        assert json.loads(result)["id"] == "def456"

    def test_deploy_python_app_sends_correct_payload(self) -> None:
        from app.agent_layer.mcp_server import deploy_python_app
        with patch("app.agent_layer.mcp_server.requests.post") as mock_post:
            mock_resp = MagicMock()
            mock_resp.json.return_value = {
                "id": "py789", "status": "PENDING_APPROVAL",
                "message": "OK",
            }
            mock_resp.raise_for_status = MagicMock()
            mock_post.return_value = mock_resp

            result = deploy_python_app("api-test", "3.11")

        sent = mock_post.call_args.kwargs.get("json") or mock_post.call_args[1]["json"]
        assert sent["name"] == "api-test"
        assert sent["action"] == "CREATE"
        assert sent["image"] == "docker.io/library/python:3.11-slim"
        assert sent["internal_port"] == 8000
        assert json.loads(result)["id"] == "py789"

    def test_delete_university_service_sends_delete_action(self) -> None:
        with patch("app.agent_layer.mcp_server.requests.post") as mock_post:
            mock_resp = MagicMock()
            mock_resp.json.return_value = {
                "id": "ghi789", "status": "PENDING_APPROVAL",
                "message": "OK",
            }
            mock_resp.raise_for_status = MagicMock()
            mock_post.return_value = mock_resp

            result = delete_university_service("old-service")

        sent = mock_post.call_args.kwargs.get("json") or mock_post.call_args[1]["json"]
        assert sent["name"] == "old-service"
        assert sent["action"] == "DELETE"
        assert "image" not in sent
        assert json.loads(result)["id"] == "ghi789"

    def test_tool_registry_has_all_tools(self) -> None:
        """The registry contains the 4 SIC tools."""
        assert "deploy_congress_web" in MCP_TOOL_REGISTRY
        assert "deploy_department_cms" in MCP_TOOL_REGISTRY
        assert "deploy_python_app" in MCP_TOOL_REGISTRY
        assert "delete_university_service" in MCP_TOOL_REGISTRY


# ===========================================================================
# ROBUSTNESS: malformed tool arguments and provider pacing
# ===========================================================================

class _ScriptedLLM(LLMClient):
    """Returns a fixed sequence of responses and records what it was sent."""

    def __init__(self, responses: list[AgentResponse]) -> None:
        self.responses = responses
        self.calls: list[list[dict]] = []

    def chat(self, messages: list[dict], tools: list[dict] | None = None) -> AgentResponse:
        self.calls.append(json.loads(json.dumps(messages)))
        return self.responses.pop(0)


class TestToolArgumentErrors:

    @pytest.mark.parametrize(
        ("raw", "expected_args", "has_error"),
        [
            ('{"users": 5}', {"users": 5}, False),
            ("", {}, False),
            (None, {}, False),
            ('{"users": 5', {}, True),
            ("[1, 2]", {}, True),
        ],
    )
    def test_parse_tool_arguments(
        self, raw: str | None, expected_args: dict, has_error: bool
    ) -> None:
        from app.agent_layer.agent import _parse_tool_arguments

        args, error = _parse_tool_arguments(raw)
        assert args == expected_args
        assert (error is not None) == has_error

    def test_malformed_arguments_are_reported_not_executed(self) -> None:
        """The tool must not run with {} and the model must see why."""
        tool = MagicMock(return_value={"ok": True})
        llm = _ScriptedLLM([
            AgentResponse(tool_calls=[ToolCall(
                id="c1", name="t", arguments={}, error="Invalid JSON in tool arguments"
            )]),
            AgentResponse(content="done"),
        ])
        agent = AgentOrchestrator(llm=llm, tool_registry={"t": tool}, tool_definitions=[])

        reply, history = agent.run("hi", [])

        assert reply == "done"
        tool.assert_not_called()
        tool_msg = next(m for m in history if m["role"] == "tool")
        assert "Invalid JSON" in json.loads(tool_msg["content"])["error"]


class TestRateLimiter:

    def test_disabled_by_default(self, monkeypatch: pytest.MonkeyPatch) -> None:
        from app.agent_layer.agent import _RateLimiter

        monkeypatch.delenv("LLM_MIN_INTERVAL_SECONDS", raising=False)
        with patch("app.agent_layer.agent.time.sleep") as sleep:
            limiter = _RateLimiter()
            limiter.wait()
            limiter.wait()
        sleep.assert_not_called()

    def test_waits_only_the_remaining_interval(self) -> None:
        from app.agent_layer.agent import _RateLimiter

        limiter = _RateLimiter(min_interval=10)
        with patch("app.agent_layer.agent.time.monotonic", side_effect=[100.0, 100.0, 104.0, 110.0]), \
             patch("app.agent_layer.agent.time.sleep") as sleep:
            limiter.wait()   # first call: nothing to wait for
            limiter.wait()   # 4 s later: waits the remaining 6 s
        sleep.assert_called_once_with(6.0)


class TestProviderFactory:
    """create_llm_client() is the only place where LLM_PROVIDER is interpreted."""

    def test_unknown_provider_is_an_error(self) -> None:
        from app.agent_layer.agent import create_llm_client

        with pytest.raises(ValueError, match="Unknown LLM_PROVIDER 'grok'"):
            create_llm_client("grok")

    @pytest.mark.parametrize(
        ("provider", "key_var"),
        [("openai", "OPENAI_API_KEY"), ("gemini", "GEMINI_API_KEY"), ("groq", "GROQ_API_KEY"),
         ("mistral", "MISTRAL_API_KEY"), ("cohere", "COHERE_API_KEY")],
    )
    def test_cloud_provider_without_key_is_an_error(
        self, provider: str, key_var: str, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from app.agent_layer.agent import create_llm_client

        monkeypatch.delenv(key_var, raising=False)
        with pytest.raises(ValueError, match=key_var):
            create_llm_client(provider)

    def test_fake_is_the_default(self, monkeypatch: pytest.MonkeyPatch) -> None:
        from app.agent_layer.agent import FakeLLMClient, create_llm_client

        monkeypatch.delenv("LLM_PROVIDER", raising=False)
        assert isinstance(create_llm_client(), FakeLLMClient)

    def test_openai_compatible_endpoints(self, monkeypatch: pytest.MonkeyPatch) -> None:
        from app.agent_layer.agent import OpenAILLMClient, create_llm_client

        monkeypatch.setenv("GROQ_API_KEY", "test-key")
        monkeypatch.setenv("GROQ_MODEL", "some-model")
        client = create_llm_client("groq")
        assert isinstance(client, OpenAILLMClient)
        assert client.model == "some-model"
        assert str(client.client.base_url).startswith("https://api.groq.com/openai/v1")

    def test_ollama_model_default(self, monkeypatch: pytest.MonkeyPatch) -> None:
        from app.agent_layer.agent import DEFAULT_OLLAMA_MODEL, resolve_model

        monkeypatch.delenv("OLLAMA_MODEL", raising=False)
        assert resolve_model("ollama") == DEFAULT_OLLAMA_MODEL


class TestTextToolCallRecovery:
    """Models that write the tool call as JSON text instead of using the API."""

    TOOLS: ClassVar[list[dict]] = [
        {"type": "function", "function": {"name": "deploy_department_cms", "parameters": {}}},
        {"type": "function", "function": {"name": "get_deployment_status", "parameters": {}}},
    ]

    @pytest.mark.parametrize(
        "content",
        [
            '{"name": "deploy_department_cms", "arguments": {"department_name": "fisica"}}',
            'Vale.\n```json\n{"name": "deploy_department_cms", "arguments": {"department_name": "fisica"}}\n```',
            '<tool_call>{"name": "deploy_department_cms", "parameters": {"department_name": "fisica"}}</tool_call>',
            '{"name": "deploy_department_cms", "arguments": "{\\"department_name\\": \\"fisica\\"}"}',
            # Tool name followed by its arguments (qwen2.5-coder:7b in multi-turn dialogues)
            'deploy_department_cms {"department_name": "fisica"}',
            'deploy_department_cms({"department_name": "fisica"})',
            '```\ndeploy_department_cms\n{"department_name": "fisica"}\n```',
        ],
    )
    def test_recovers_known_formats(self, content: str) -> None:
        from app.agent_layer.agent import _recover_text_tool_calls

        calls, _ = _recover_text_tool_calls(content, self.TOOLS)
        assert [(c.name, c.arguments) for c in calls] == [
            ("deploy_department_cms", {"department_name": "fisica"})
        ]

    def test_name_before_arguments_keeps_surrounding_text(self) -> None:
        from app.agent_layer.agent import _recover_text_tool_calls

        content = 'Te lo tramito: get_deployment_status({"deployment_id": "ab12cd34"}) ahora mismo.'
        calls, remaining = _recover_text_tool_calls(content, self.TOOLS)
        assert [(c.name, c.arguments) for c in calls] == [("get_deployment_status", {"deployment_id": "ab12cd34"})]
        assert remaining == "Te lo tramito:  ahora mismo."

    def test_keeps_surrounding_text(self) -> None:
        from app.agent_layer.agent import _recover_text_tool_calls

        content = 'Te lo tramito.\n{"name": "get_deployment_status", "arguments": {"deployment_id": "ab12cd34"}}'
        _, remaining = _recover_text_tool_calls(content, self.TOOLS)
        assert remaining == "Te lo tramito."

    @pytest.mark.parametrize(
        "content",
        [
            "Texto normal sin llamadas.",
            '{"name": "rm_everything", "arguments": {}}',          # not offered
            '{"name": "deploy_department_cms", "arguments": [1]}',  # not an object
            '{"config": {"name": "deploy_department_cms"}}',       # nested, not a call
            '{"name": "deploy_department_cms", "arguments": {',    # truncated
            'rm_everything {"path": "/"}',                           # name before args, not offered
            'deploy_department_cms [1, 2]',                          # name before a non-object
        ],
    )
    def test_ignores_everything_else(self, content: str) -> None:
        from app.agent_layer.agent import _recover_text_tool_calls

        calls, remaining = _recover_text_tool_calls(content, self.TOOLS)
        assert calls == []
        assert remaining == content

    def test_orchestrator_executes_recovered_call(self) -> None:
        tool = MagicMock(return_value={"id": "ab12cd34", "status": "PENDING_APPROVAL"})
        llm = _ScriptedLLM([
            AgentResponse(content='{"name": "deploy_department_cms", "arguments": {"department_name": "fisica"}}'),
            AgentResponse(content="Solicitud ab12cd34 enviada al SIC."),
        ])
        agent = AgentOrchestrator(
            llm=llm, tool_registry={"deploy_department_cms": tool}, tool_definitions=self.TOOLS
        )

        reply, history = agent.run("WordPress para Física", [])

        tool.assert_called_once_with(department_name="fisica")
        assert reply == "Solicitud ab12cd34 enviada al SIC."
        assistant = next(m for m in history if m.get("tool_calls"))
        assert assistant["content"] is None  # the raw JSON is not kept as text


class TestProviderExtraFields:
    """Gemini 3 rejects the next request unless the tool call's thought signature is echoed."""

    def test_extra_fields_are_echoed_in_history(self) -> None:
        signature = {"extra_content": {"google": {"thought_signature": "sig=="}}}
        llm = _ScriptedLLM([
            AgentResponse(tool_calls=[ToolCall(id="c1", name="t", arguments={}, extra=signature)]),
            AgentResponse(content="ok"),
        ])
        agent = AgentOrchestrator(llm=llm, tool_registry={"t": lambda: {"ok": True}}, tool_definitions=[])

        agent.run("hola", [])

        sent_second = llm.calls[1]
        tool_call = next(m for m in sent_second if m.get("tool_calls"))["tool_calls"][0]
        assert tool_call["extra_content"] == signature["extra_content"]
        assert tool_call["function"]["name"] == "t"

    def test_provider_extra_ignores_standard_keys(self) -> None:
        from app.agent_layer.agent import _provider_extra

        class _TC:
            def model_dump(self, exclude_none: bool = False) -> dict:
                return {"id": "1", "type": "function", "index": 0, "function": {}, "extra_content": {"a": 1}}

        assert _provider_extra(_TC()) == {"extra_content": {"a": 1}}


class TestToolMessageFormatPerProvider:
    """The orchestrator's tool results are adapted to what each provider accepts."""

    HISTORY: ClassVar[list[dict]] = [
        {"role": "user", "content": "hola"},
        {"role": "tool", "tool_call_id": "c1", "name": "deploy_database", "content": "{}"},
    ]

    def test_litellm_drops_the_name_key_rejected_by_cohere(self) -> None:
        from app.agent_layer.agent import LiteLLMClient

        message = MagicMock(content="ok", tool_calls=None)
        with patch("litellm.completion", return_value=MagicMock(choices=[MagicMock(message=message)])) as completion:
            LiteLLMClient("cohere/command-r-plus-08-2024").chat(list(self.HISTORY))

        sent = completion.call_args.kwargs["messages"]
        assert sent[1] == {"role": "tool", "tool_call_id": "c1", "content": "{}"}
        assert sent[0] == self.HISTORY[0]
        assert "name" in self.HISTORY[1], "the orchestrator history must not be mutated"

    def test_ollama_receives_tool_name(self) -> None:
        from app.agent_layer.agent import OllamaLLMClient

        client = OllamaLLMClient(model="m", host="http://localhost:1")
        fake_sdk = MagicMock()
        fake_sdk.Client.return_value.chat.return_value = MagicMock(message=MagicMock(content="ok", tool_calls=None))
        client._ollama = fake_sdk

        client.chat(list(self.HISTORY))

        sent = fake_sdk.Client.return_value.chat.call_args.kwargs["messages"]
        assert sent[1]["tool_name"] == "deploy_database"
        assert "name" not in sent[1]
        assert self.HISTORY[1]["name"] == "deploy_database"


class TestRejectedGenerationRecovery:
    """Groq returns HTTP 400 tool_use_failed with the model's text in failed_generation."""

    TOOLS: ClassVar[list[dict]] = [{"type": "function", "function": {"name": "get_deployment_status"}}]

    @staticmethod
    def _error(body: object) -> Exception:
        exc = Exception("400")
        exc.body = body  # type: ignore[attr-defined]
        return exc

    def test_tool_call_written_as_text_is_recovered(self) -> None:
        from app.agent_layer.agent import _recover_rejected_generation

        generation = 'Compruebo tu solicitud.\n<tool_call>\n{"name": "get_deployment_status", ' \
                     '"arguments": {"deployment_id": "f1fc9895"}}\n</tool_call>'
        response = _recover_rejected_generation(
            self._error({"code": "tool_use_failed", "failed_generation": generation}), self.TOOLS
        )

        assert response is not None
        assert [(c.name, c.arguments) for c in response.tool_calls] == [
            ("get_deployment_status", {"deployment_id": "f1fc9895"})
        ]

    @pytest.mark.parametrize(
        "body",
        [
            None,
            {"code": "invalid_api_key", "failed_generation": "{}"},
            {"code": "tool_use_failed", "failed_generation": "<tool_call>"},
            {"code": "tool_use_failed", "failed_generation": '{"name": "rm_rf", "arguments": {}}'},
        ],
    )
    def test_anything_else_is_not_swallowed(self, body: object) -> None:
        from app.agent_layer.agent import _recover_rejected_generation

        assert _recover_rejected_generation(self._error(body), self.TOOLS) is None


class TestLiteLLMRateLimitBackoff:
    def test_backs_off_and_retries_after_429(self, monkeypatch: pytest.MonkeyPatch) -> None:
        import litellm

        from app.agent_layer.agent import LiteLLMClient

        monkeypatch.setenv("LLM_MAX_RETRIES", "3")
        ok = MagicMock(choices=[MagicMock(message=MagicMock(content="ok", tool_calls=None))])
        limited = litellm.RateLimitError(message="20 calls / minute", llm_provider="cohere", model="m")
        sleeps: list[float] = []
        with patch("litellm.completion", side_effect=[limited, limited, ok]) as completion, \
                patch("app.agent_layer.agent.time.sleep", side_effect=sleeps.append):
            response = LiteLLMClient("cohere/m").chat([{"role": "user", "content": "hola"}])

        assert response.content == "ok"
        assert completion.call_count == 3
        assert all(call.kwargs["num_retries"] == 0 for call in completion.call_args_list)
        assert sleeps == [5.0, 10.0]

    def test_gives_up_after_the_configured_retries(self, monkeypatch: pytest.MonkeyPatch) -> None:
        import litellm

        from app.agent_layer.agent import LiteLLMClient

        monkeypatch.setenv("LLM_MAX_RETRIES", "1")
        limited = litellm.RateLimitError(message="quota", llm_provider="cohere", model="m")
        with patch("litellm.completion", side_effect=limited), \
                patch("app.agent_layer.agent.time.sleep"), pytest.raises(litellm.RateLimitError):
            LiteLLMClient("cohere/m").chat([{"role": "user", "content": "hola"}])


class TestReasoningIsHiddenFromTheUser:
    @pytest.mark.parametrize(
        ("content", "expected"),
        [
            ("<think></think>Hola, soy el asistente.", "Hola, soy el asistente."),
            ("<think>\nEl usuario quiere una web.\n</think>\n\n¿Cómo se llama el congreso?",
             "¿Cómo se llama el congreso?"),
            ("<think>razonamiento cortado por el límite", None),
            ("Sin razonamiento.", "Sin razonamiento."),
            (None, None),
        ],
    )
    def test_strip_reasoning(self, content: str | None, expected: str | None) -> None:
        from app.agent_layer.agent import _strip_reasoning

        assert _strip_reasoning(content) == expected

    def test_orchestrator_reply_has_no_reasoning(self) -> None:
        llm = _ScriptedLLM([AgentResponse(content="<think>pienso</think>¿Qué nombre tendrá?")])
        agent = AgentOrchestrator(llm=llm, tool_registry={}, tool_definitions=[])

        reply, history = agent.run("Necesito una web", [])

        assert reply == "¿Qué nombre tendrá?"
        assert history[-1]["content"] == "¿Qué nombre tendrá?"
