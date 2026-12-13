"""
Metamorphic battery under production conditions (see docs/evaluation.md).

test_metamorphic.py measures the raw model: a generic tool, no system prompt.
This battery measures the model the way the chat uses it:

- the chat's SYSTEM_PROMPT and the MCP catalog (mcp_server.TOOL_DEFINITIONS);
- the same post-processing as AgentOrchestrator: reasoning blocks stripped and
  tool calls written as JSON text recovered (agent._recover_text_tool_calls);
- the oracle compares the two requests of each relation with each other, on the
  payload the MCP server would send to the backend (names normalized to
  DNS-1123, defaults applied), not on the raw arguments;
- every relation is repeated (METAMORPHIC_REPS, 3 by default with a real model).

The backend is never called: `_send_intent` is replaced by a function that
records the payload. Without RUN_REAL_LLM=true a scripted client answers with
the expected calls (some written as text), which checks the harness in CI.

Failure messages start with "no call:" (one of the two requests got no valid
tool call) or "mismatch:" (both got one, but the tool or the payload differ);
scripts/run_metamorphic.py --battery system reads them.
"""

from __future__ import annotations

import json
import os
import typing

import pytest

from app.agent_layer import mcp_server
from app.agent_layer.agent import (
    AgentResponse,
    LLMClient,
    ToolCall,
    _recover_text_tool_calls,
    _strip_reasoning,
    create_llm_client,
)
from app.agent_layer.chat_app import SYSTEM_PROMPT

REAL = os.getenv("RUN_REAL_LLM") == "true"
REPS = int(os.getenv("METAMORPHIC_REPS") or (3 if REAL else 1))

Messages = list[dict[str, str]]


def _user(text: str) -> Messages:
    return [{"role": "user", "content": text}]


class Relation(typing.NamedTuple):
    id: str
    transformation: str
    source: Messages
    follow_up: Messages
    expected_tool: str
    expected_arguments: dict[str, typing.Any]


RELATIONS = [
    Relation(
        "mr1_order_permutation", "order of the data",
        _user("Necesito una base de datos PostgreSQL 16 con 20 GB para el proyecto genómica."),
        _user("Para el proyecto genómica: 20 GB de almacenamiento en una base de datos PostgreSQL 16."),
        "deploy_database",
        {"db_type": "postgresql", "version": "16", "storage_gb": 20, "project_name": "genómica"},
    ),
    Relation(
        "mr2_noise_invariance", "greetings and courtesy text",
        _user("Necesito la web del congreso de IA 2026."),
        _user("¡Hola, buenos días, equipo del SIC! Cuando tengáis un hueco: necesito la web del "
              "congreso de IA 2026. Muchas gracias de antemano y un saludo cordial."),
        "deploy_congress_web", {"project_name": "congreso de IA 2026"},
    ),
    Relation(
        "mr3_case_invariance", "upper case",
        _user("Quiero un WordPress para el departamento de Matemáticas."),
        _user("QUIERO UN WORDPRESS PARA EL DEPARTAMENTO DE MATEMÁTICAS."),
        "deploy_department_cms", {"department_name": "Matemáticas"},
    ),
    Relation(
        "mr4_incremental_context", "data spread over several turns",
        _user("Necesito una base de datos MySQL 8.0 de 10 GB para el proyecto biblioteca."),
        [
            {"role": "user", "content": "Necesito una base de datos para el proyecto biblioteca."},
            {"role": "assistant", "content": "¿Qué motor y versión necesitas: PostgreSQL, MySQL o Redis?"},
            {"role": "user", "content": "MySQL 8.0."},
            {"role": "assistant", "content": "¿Cuánto almacenamiento necesitas?"},
            {"role": "user", "content": "10 GB."},
        ],
        "deploy_database",
        {"db_type": "mysql", "version": "8.0", "storage_gb": 10, "project_name": "biblioteca"},
    ),
    Relation(
        "mr5_paraphrasing", "paraphrase",
        _user("Necesito desplegar una API en Python 3.11 llamada portal-tfg."),
        _user("¿Podrías poner en marcha el servicio portal-tfg? Es una aplicación escrita en "
              "Python, en concreto la versión 3.11."),
        "deploy_python_app", {"project_name": "portal-tfg", "python_version": "3.11"},
    ),
    Relation(
        "mr6_language_invariance", "English instead of Spanish",
        _user("Da de baja el servicio congreso-ia-2024, por favor."),
        _user("Please decommission the congreso-ia-2024 service."),
        "delete_university_service", {"service_name": "congreso-ia-2024"},
    ),
]


# ---------------------------------------------------------------------------
# Harness
# ---------------------------------------------------------------------------

class ScriptedLLMClient(LLMClient):
    """Offline stand-in: answers each relation with its expected call.

    Even relations get the call through the tool API, odd ones as JSON text in
    the content (as some local models do), so the text recovery is exercised.
    """

    def chat(self, messages: list[dict], tools: list[dict] | None = None) -> AgentResponse:
        conversation = [m["content"] for m in messages if m["role"] == "user"]
        for index, relation in enumerate(RELATIONS):
            for variant in (relation.source, relation.follow_up):
                if conversation == [m["content"] for m in variant if m["role"] == "user"]:
                    if index % 2:
                        text = json.dumps({"name": relation.expected_tool,
                                           "arguments": relation.expected_arguments}, ensure_ascii=False)
                        return AgentResponse(content=f"```json\n{text}\n```", tool_calls=[])
                    return AgentResponse(content=None, tool_calls=[
                        ToolCall(id="call_0", name=relation.expected_tool,
                                 arguments=dict(relation.expected_arguments))])
        return AgentResponse(content="¿Puedes darme más detalles?", tool_calls=[])


def first_tool_call(client: LLMClient, conversation: Messages) -> tuple[ToolCall | None, str]:
    """The first tool call of one ReAct step, post-processed as AgentOrchestrator does, and the text."""
    messages = [{"role": "system", "content": SYSTEM_PROMPT}, *conversation]
    response = client.chat(messages, mcp_server.TOOL_DEFINITIONS)
    text = _strip_reasoning(response.content) or ""
    calls = response.tool_calls
    if not calls:
        calls, _ = _recover_text_tool_calls(text, mcp_server.TOOL_DEFINITIONS)
    return (calls[0] if calls else None), text


def backend_payload(call: ToolCall, monkeypatch: pytest.MonkeyPatch) -> dict[str, typing.Any] | None:
    """The payload the MCP server would send to the backend for this call (None if invalid)."""
    sent: list[dict[str, typing.Any]] = []

    def record(payload: dict[str, typing.Any]) -> dict[str, typing.Any]:
        sent.append(payload)
        return {"id": "recorded", "status": "PENDING_APPROVAL"}

    monkeypatch.setattr(mcp_server, "_send_intent", record)
    entry = mcp_server.TOOL_REGISTRY.get(call.name)
    if entry is None:
        return None
    try:
        entry(**call.arguments)  # SDK validation, defaults and normalization, as in tools/call
    except Exception:  # arguments the server cannot take count as an invalid call
        return None
    return sent[0] if sent else None


def describe(call: ToolCall | None, payload: dict[str, typing.Any] | None, text: str = "") -> str:
    if call is None:
        return "no tool call" + (f" (answer: {' '.join(text.split())[:200]})" if text else "")
    return f"{call.name} → {json.dumps(payload, ensure_ascii=False) if payload else 'invalid arguments'}"


Result = tuple[ToolCall | None, dict[str, typing.Any] | None]


def verdict(results: list[Result]) -> str:
    """pass, "no call" (a request without a valid call) or "mismatch" (different tool or payload)."""
    (call_a, payload_a), (call_b, payload_b) = results
    if call_a is None or call_b is None or payload_a is None or payload_b is None:
        return "no call"
    return "pass" if (call_a.name, payload_a) == (call_b.name, payload_b) else "mismatch"


def test_verdict_classifies_outcomes() -> None:
    call = ToolCall(id="a", name="deploy_python_app", arguments={})
    payload = {"name": "portal-tfg", "image": "docker.io/library/python:3.11-slim"}
    assert verdict([(call, payload), (call, dict(payload))]) == "pass"
    assert verdict([(call, payload), (None, None)]) == "no call"
    assert verdict([(call, payload), (call, None)]) == "no call"  # invalid arguments
    assert verdict([(call, payload), (call, {**payload, "name": "portal"})]) == "mismatch"


def test_payload_normalizes_names(monkeypatch: pytest.MonkeyPatch) -> None:
    """Two spellings of the same name reach the backend as the same service."""
    a = ToolCall(id="a", name="deploy_department_cms", arguments={"department_name": "Matemáticas"})
    b = ToolCall(id="b", name="deploy_department_cms", arguments={"department_name": "MATEMATICAS"})
    assert backend_payload(a, monkeypatch) == backend_payload(b, monkeypatch)
    invalid = ToolCall(id="c", name="deploy_database", arguments={"db_type": "oracle", "version": "19", "project_name": "x",
                                                                   "storage_gb": 5})
    assert backend_payload(invalid, monkeypatch) is None


@pytest.fixture
def client() -> LLMClient:
    if REAL:
        return create_llm_client(os.getenv("LLM_PROVIDER") or "ollama")
    return ScriptedLLMClient()


@pytest.mark.parametrize("rep", range(1, REPS + 1))
@pytest.mark.parametrize("relation", RELATIONS, ids=[r.id for r in RELATIONS])
def test_relation(relation: Relation, rep: int, client: LLMClient,
                  monkeypatch: pytest.MonkeyPatch, record_property: typing.Callable[[str, object], None]) -> None:
    expected = ToolCall(id="expected", name=relation.expected_tool, arguments=relation.expected_arguments)
    expected_payload = backend_payload(expected, monkeypatch)
    assert expected_payload is not None  # the oracle itself must be a valid call

    results: list[Result] = []
    texts: list[str] = []
    for conversation in (relation.source, relation.follow_up):
        call, text = first_tool_call(client, conversation)
        payload = backend_payload(call, monkeypatch) if call else None
        results.append((call, payload))
        texts.append(text)
    (call_a, payload_a), (call_b, payload_b) = results

    record_property("source", describe(call_a, payload_a, texts[0]))
    record_property("follow_up", describe(call_b, payload_b, texts[1]))
    correct = sum(call is not None and call.name == expected.name and payload == expected_payload
                  for call, payload in results)
    record_property("correct", correct)

    outcome = verdict(results)
    if outcome != "pass":
        pytest.fail(f"{outcome}: source={describe(call_a, payload_a)}; follow_up={describe(call_b, payload_b)}")
