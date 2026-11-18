"""
LLM Agent Orchestrator.

Decouples the orchestration logic (tool-calling loop) from the concrete
LLM client, making it 100% testable with mocks.

Components:
  - ToolCall / AgentResponse: communication dataclasses.
  - LLMClient (ABC): interface that any provider must implement.
  - FakeLLMClient: simulation without API key for dev and demo.
  - OllamaLLMClient: native Ollama client (free, local, zero data retention).
  - OpenAILLMClient: OpenAI API client (also compatible with Ollama /v1).
  - AgentOrchestrator: ReAct (Reason + Act) loop that executes tools.

Provider selection (LLM_PROVIDER env var, see create_llm_client):
  - 'fake'    → FakeLLMClient (no API key required)
  - 'ollama'  → OllamaLLMClient (requires local Ollama server)
  - 'openai' / 'gemini' / 'groq' / 'mistral' → OpenAILLMClient (OpenAI-compatible APIs)
  - 'cohere'  → LiteLLMClient (requires COHERE_API_KEY)
"""

from __future__ import annotations

import contextlib
import json
import logging
import os
import re
import threading
import time
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from app.agent_layer.tools import TOOL_DEFINITIONS, TOOL_REGISTRY

DEFAULT_OLLAMA_MODEL = "hf.co/ibm-granite/granite-4.0-h-tiny-GGUF:Q4_K_M"

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Dataclasses
# ---------------------------------------------------------------------------

@dataclass
class ToolCall:
    """Represents a tool invocation requested by the LLM."""

    id: str
    name: str
    arguments: dict
    # Set when the provider returned arguments that are not a JSON object: the
    # orchestrator reports it to the model instead of calling the tool with {}.
    error: str | None = None
    # Provider-specific fields that must be echoed back in the history, e.g.
    # Gemini 3's `extra_content.google.thought_signature` (without it the next
    # request is rejected with HTTP 400).
    extra: dict = field(default_factory=dict)


_STANDARD_TOOL_CALL_KEYS = {"id", "type", "function", "index"}


def _provider_extra(tc: object) -> dict:
    """Non-standard fields of an OpenAI-style tool call, to be sent back unchanged."""
    dump = getattr(tc, "model_dump", None)
    data = dump(exclude_none=True) if callable(dump) else {}
    return {k: v for k, v in data.items() if k not in _STANDARD_TOOL_CALL_KEYS}


def _parse_tool_arguments(raw: str | None) -> tuple[dict, str | None]:
    """Parses the JSON arguments string of an OpenAI-style tool call."""
    if not raw:
        return {}, None
    try:
        args = json.loads(raw)
    except json.JSONDecodeError as exc:
        return {}, f"Invalid JSON in tool arguments ({exc.msg}): {raw[:200]}"
    if not isinstance(args, dict):
        return {}, f"Tool arguments must be a JSON object, got: {raw[:200]}"
    return args, None


_REASONING_BLOCK = re.compile(r"<think>.*?(?:</think>|$)", re.DOTALL | re.IGNORECASE)


def _strip_reasoning(content: str | None) -> str | None:
    """
    Removes the <think>...</think> blocks that reasoning models write inline when
    their runtime does not separate them: they are not meant for the user. An
    unterminated block (the token limit cut it) is removed to the end.
    """
    if not content or "<think" not in content.lower():
        return content
    stripped = _REASONING_BLOCK.sub("", content).strip()
    return stripped or None


# A tool name right before an opening brace, optionally with "(": `name {` or `name({`.
_TOOL_NAME_BEFORE_ARGS = re.compile(r"\b([A-Za-z_]\w*)\s*\(?\s*$")


def _recover_text_tool_calls(
    content: str | None, tools: list[dict] | None
) -> tuple[list[ToolCall], str | None]:
    """Recovers tool calls that a model wrote as JSON text instead of using the API.

    Small local models (e.g. qwen2.5-coder:7b on Ollama) often answer with
    `{"name": "<tool>", "arguments": {...}}` in the message content, sometimes
    inside a ```json fence or <tool_call> tags. Some write the tool name followed
    by its arguments: `deploy_congress_web {"project_name": ...}` (also with
    parentheses). Only calls to a tool offered in this request whose arguments
    are a JSON object are accepted; anything else stays as text. The HITL gate is unaffected: a
    recovered call goes through the same validation and approval as any other.

    Returns:
        (recovered tool calls, remaining text or None if nothing is left).
    """
    if not content or not tools:
        return [], content
    names = {t.get("function", {}).get("name") for t in tools}
    decoder = json.JSONDecoder()
    calls: list[ToolCall] = []
    spans: list[tuple[int, int]] = []
    pos = 0
    while (start := content.find("{", pos)) != -1:
        try:
            obj, end = decoder.raw_decode(content, start)
        except json.JSONDecodeError:
            pos = start + 1
            continue
        pos = end
        if not isinstance(obj, dict):
            continue
        if obj.get("name") in names:
            name = obj["name"]
            args = obj.get("arguments", obj.get("parameters", {}))
        elif (prefix := _TOOL_NAME_BEFORE_ARGS.search(content, 0, start)) and prefix.group(1) in names:
            # `tool_name {...}` or `tool_name({...})`: the object is the arguments.
            name, args = prefix.group(1), obj
            start = prefix.start(1)
            closing = re.match(r"\s*\)", content[end:])
            if closing:
                end += closing.end()
                pos = end
        else:
            continue
        if isinstance(args, str):
            args, error = _parse_tool_arguments(args)
            if error:
                continue
        if not isinstance(args, dict):
            continue
        calls.append(ToolCall(id=f"text_{uuid.uuid4().hex[:8]}", name=name, arguments=args))
        spans.append((start, end))
    if not calls:
        return [], content
    remaining = content
    for start, end in reversed(spans):
        remaining = remaining[:start] + remaining[end:]
    remaining = re.sub(r"```(?:json)?\s*```|</?tool_call>", "", remaining).strip()
    return calls, remaining or None


class _RateLimiter:
    """Optional minimum interval between calls to a provider (free-tier quotas).

    Configured with LLM_MIN_INTERVAL_SECONDS (default 0 = disabled). It only waits
    for the time remaining since the previous call, so it adds no latency when
    calls are already spaced out. Transient 429/5xx errors are handled separately
    by the SDK retries (LLM_MAX_RETRIES).
    """

    def __init__(self, min_interval: float | None = None) -> None:
        self.min_interval = (
            float(os.getenv("LLM_MIN_INTERVAL_SECONDS", "0"))
            if min_interval is None
            else min_interval
        )
        self._last_call = float("-inf")
        self._lock = threading.Lock()

    def wait(self) -> None:
        if self.min_interval <= 0:
            return
        with self._lock:
            remaining = self._last_call + self.min_interval - time.monotonic()
            if remaining > 0:
                time.sleep(remaining)
            self._last_call = time.monotonic()


def _rate_limit_backoff(attempt: int) -> float:
    """Seconds to wait before retry `attempt` (0-based) after HTTP 429: 5, 10, 20, 40, 60..."""
    return float(min(60, 5 * 2**attempt))


def _max_retries() -> int:
    return int(os.getenv("LLM_MAX_RETRIES", "5"))


def _request_timeout() -> float:
    """Seconds a single LLM request may take before it is abandoned."""
    return float(os.getenv("LLM_TIMEOUT_SECONDS", "120"))


def _max_tokens() -> int:
    """Upper bound on generated tokens per call: a looping model cannot hang the chat."""
    return int(os.getenv("LLM_MAX_TOKENS", "1024"))


@dataclass
class AgentResponse:
    """LLM Response: free text and/or tool calls."""

    content: str | None = None
    tool_calls: list[ToolCall] = field(default_factory=list)


# ---------------------------------------------------------------------------
# LLM Client — Abstract Interface
# ---------------------------------------------------------------------------

class LLMClient(ABC):
    """
    Contract for any LLM client (OpenAI, LiteLLM, Ollama...).
    Receives messages + tools, returns an AgentResponse.
    """

    @abstractmethod
    def chat(
        self,
        messages: list[dict],
        tools: list[dict] | None = None,
    ) -> AgentResponse:
        ...


# ---------------------------------------------------------------------------
# Fake LLM — Rule-based simulation for demo
# ---------------------------------------------------------------------------

class FakeLLMClient(LLMClient):  # pragma: no cover
    """
    Mocked LLM client that uses pattern-matching to extract
    deployment parameters from the user's text.

    Perfect for local development and demos without an API key.
    """

    SYSTEM_PROMPT = (
        "You are a deployment assistant. You help teams "
        "request deployments in the OKD cluster easily."
    )

    def chat(
        self,
        messages: list[dict],
        tools: list[dict] | None = None,
    ) -> AgentResponse:
        last = messages[-1]

        # ── After executing a tool -> summarize result ────
        if last.get("role") == "tool":
            return self._summarize_tool_result(last, messages)

        # ── User message -> extract parameters ────────────────────
        params = self._extract_params_from_history(messages)
        name = params.get("name")
        image = params.get("image")
        port = params.get("internal_port")
        users = params.get("users")

        # If there are users but we haven't calculated resources -> calculate
        if users and not self._has_resource_result(messages):
            return AgentResponse(
                content=None,
                tool_calls=[
                    ToolCall(
                        id=f"call_{uuid.uuid4().hex[:6]}",
                        name="calculate_optimal_resources",
                        arguments={"users": users},
                    ),
                ],
            )

        # If we have name + image + port -> deploy
        if name and image and port:
            cpu = params.get("cpu", "250m")
            ram = params.get("ram", "128Mi")
            return AgentResponse(
                content=None,
                tool_calls=[
                    ToolCall(
                        id=f"call_{uuid.uuid4().hex[:6]}",
                        name="format_deployment_intent",
                        arguments={
                            "name": name,
                            "image": image,
                            "internal_port": port,
                            "cpu": cpu,
                            "ram": ram,
                        },
                    ),
                ],
            )

        # Missing data -> ask
        missing = []
        if not name:
            missing.append("the **name** of the service")
        if not image:
            missing.append("the container **image** (e.g. `nginx:1.25.3`)")
        if not port:
            missing.append("the internal **port**")

        return AgentResponse(
            content=(
                "I need some more information to prepare the deployment:\n"
                + "\n".join(f"- {m}" for m in missing)
                + "\n\nCould you provide them?"
            ),
        )

    # ── Private helpers ───────────────────────────────────────────────

    def _extract_params_from_history(self, messages: list[dict]) -> dict:
        """Extracts deployment parameters from all user messages."""
        all_text = " ".join(
            m.get("content", "")
            for m in messages
            if m.get("role") == "user" and m.get("content")
        ).lower()

        params: dict = {}

        # Image: word:tag or word/word:tag (exclude :latest-like that doesn't look like image)
        img_match = re.search(r"([\w\-]+(?:/[\w\-]+)?:[\w\.\-]+)", all_text)
        if img_match:
            params["image"] = img_match.group(1)

        # Port: number after "puerto" (we keep "puerto" since the UI is in Spanish)
        port_match = re.search(r"(?:puerto|port)\s+(\d+)", all_text)
        if port_match:
            params["internal_port"] = int(port_match.group(1))

        # Service name
        # Try explicit naming first
        name_match = re.search(r"(?:llamad[oa]|nombre de|nombre|name)[\s:\"']+([\w\-]+)", all_text)
        if not name_match:
            # Fallback to general verbs
            name_match = re.search(r"(?:servicio|desplegar|deploy)[\s:\"']+([\w\-]+)", all_text)

        if name_match:
            val = name_match.group(1)
            if val in ("un", "una", "el", "la", "a", "an", "the"):
                # fallback attempt, match after the stop word
                name_match2 = re.search(rf"{val}\s+([\w\-]+)", all_text[name_match.end(0)-len(val)-1:])
                if name_match2:
                    params["name"] = name_match2.group(1)
            else:
                params["name"] = val

        # Users
        users_match = re.search(r"(\d+)\s*usuarios", all_text)
        if users_match:
            params["users"] = int(users_match.group(1))

        # If resources are calculated, inject them
        resources = self._get_resource_result(messages)
        if resources:
            params["cpu"] = resources.get("cpu", "250m")
            params["ram"] = resources.get("ram", "128Mi")

        return params

    def _has_resource_result(self, messages: list[dict]) -> bool:
        return any(
            m.get("role") == "tool" and m.get("name") == "calculate_optimal_resources"
            for m in messages
        )

    def _get_resource_result(self, messages: list[dict]) -> dict | None:
        for m in reversed(messages):
            if m.get("role") == "tool" and m.get("name") == "calculate_optimal_resources":
                return dict(json.loads(m["content"]))
        return None

    def _summarize_tool_result(
        self, tool_msg: dict, messages: list[dict],
    ) -> AgentResponse:
        tool_name = tool_msg.get("name", "")
        result = json.loads(tool_msg.get("content", "{}"))

        if tool_name == "format_deployment_intent":
            deploy_id = result.get("id", "???")
            return AgentResponse(
                content=(
                    f"✅ **Request sent for review.**\n\n"
                    f"- **ID:** `{deploy_id}`\n"
                    f"- **Status:** Pending approval\n\n"
                    f"An IT technician will review it in the "
                    f"[HITL dashboard](http://localhost:8000/frontend/index.html)."
                ),
            )

        if tool_name == "calculate_optimal_resources":
            tier = result.get("tier", "")
            cpu = result.get("cpu", "")
            ram = result.get("ram", "")
            # Continue with deployment -> re-parse history
            params = self._extract_params_from_history(messages)
            name = params.get("name")
            image = params.get("image")
            port = params.get("internal_port")

            if name and image and port:
                return AgentResponse(
                    content=(
                        f"📊 For your volume of users I recommend tier "
                        f"**{tier}** ({cpu} CPU, {ram} RAM). Sending request..."
                    ),
                    tool_calls=[
                        ToolCall(
                            id=f"call_{uuid.uuid4().hex[:6]}",
                            name="format_deployment_intent",
                            arguments={
                                "name": name,
                                "image": image,
                                "internal_port": port,
                                "cpu": cpu,
                                "ram": ram,
                            },
                        ),
                    ],
                )

            return AgentResponse(
                content=(
                    f"📊 Recommended resources: **{tier}** ({cpu} CPU, {ram} RAM).\n"
                    f"Give me the service name, image, and port to continue."
                ),
            )

        return AgentResponse(content=f"Tool `{tool_name}` executed.")


# ---------------------------------------------------------------------------
# OpenAI LLM Client (compatible with Ollama / LiteLLM)
# ---------------------------------------------------------------------------

def _recover_rejected_generation(exc: Exception, tools: list[dict] | None) -> AgentResponse | None:
    """
    Groq answers HTTP 400 ``tool_use_failed`` when the model wrote its tool call as
    text it could not parse, and returns that text as ``failed_generation``. The
    same recovery used for local models extracts the call from it; if nothing
    can be recovered the caller re-raises the original error.
    """
    body = getattr(exc, "body", None)
    if not isinstance(body, dict):
        return None
    nested = body.get("error")
    error: dict = nested if isinstance(nested, dict) else body
    generation = error.get("failed_generation")
    if error.get("code") != "tool_use_failed" or not isinstance(generation, str):
        return None
    calls, remaining = _recover_text_tool_calls(generation, tools or [])
    if not calls:
        return None
    logger.warning("Recovered %d tool call(s) from a generation rejected by the provider", len(calls))
    return AgentResponse(content=remaining, tool_calls=calls)


class OpenAILLMClient(LLMClient):  # pragma: no cover
    """
    Real LLM client using the OpenAI API.
    Compatible with local Ollama (http://localhost:11434/v1).
    """

    def __init__(
        self,
        model: str = "llama3.1",
        base_url: str | None = None,
        api_key: str | None = None,
    ) -> None:
        from openai import OpenAI

        self.model = model
        # The SDK retries 429/5xx with exponential backoff and honours Retry-After.
        self.client = OpenAI(
            base_url=base_url or os.getenv("LLM_BASE_URL", "http://localhost:11434/v1"),
            api_key=api_key or os.getenv("LLM_API_KEY", "ollama"),
            max_retries=_max_retries(),
            timeout=_request_timeout(),
        )
        self._rate_limiter = _RateLimiter()

    def chat(
        self,
        messages: list[dict],
        tools: list[dict] | None = None,
    ) -> AgentResponse:
        kwargs: dict = {
            "model": self.model,
            "messages": messages,
            "max_tokens": _max_tokens(),
        }
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"

        import openai

        self._rate_limiter.wait()
        try:
            response = self.client.chat.completions.create(**kwargs)
        except openai.BadRequestError as exc:
            recovered = _recover_rejected_generation(exc, tools)
            if recovered is None:
                raise
            return recovered
        choice = response.choices[0].message

        agent_response = AgentResponse(content=choice.content)

        if choice.tool_calls:
            for tc in choice.tool_calls:
                # The LLM generates the arguments as a JSON string
                args, error = _parse_tool_arguments(tc.function.arguments)
                agent_response.tool_calls.append(
                    ToolCall(
                        id=tc.id,
                        name=tc.function.name,
                        arguments=args,
                        error=error,
                        extra=_provider_extra(tc),
                    )
                )

        return agent_response

# ---------------------------------------------------------------------------
# LiteLLM Client — Universal Interface
# ---------------------------------------------------------------------------

class LiteLLMClient(LLMClient):  # pragma: no cover
    """
    Client using litellm to support any provider (Cohere, Anthropic, etc).
    """

    # pyrefly: ignore [unannotated-return]
    def __init__(
        self,
        model: str,
    ):
        self.model = model
        self._rate_limiter = _RateLimiter()

    def chat(
        self,
        messages: list[dict],
        tools: list[dict] | None = None,
    ) -> AgentResponse:
        import litellm

        kwargs: dict = {
            "model": self.model,
            # Cohere rejects the "name" key on tool results (it is not part of the
            # OpenAI tool message either): the tool_call_id is what links them.
            "messages": [
                {k: v for k, v in m.items() if k != "name"} if m.get("role") == "tool" else m
                for m in messages
            ],
        }
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"

        # LiteLLM's own retries fire immediately: on a per-minute quota (Cohere
        # trial: 20 calls/min) that keeps the window saturated. Back off instead.
        retries = _max_retries()
        for attempt in range(retries + 1):
            self._rate_limiter.wait()
            try:
                response = litellm.completion(
                    **kwargs, num_retries=0, timeout=_request_timeout(), max_tokens=_max_tokens()
                )
                break
            except litellm.RateLimitError:
                if attempt == retries:
                    raise
                time.sleep(_rate_limit_backoff(attempt))
        # pyrefly: ignore [missing-attribute]
        choice = response.choices[0].message

        agent_response = AgentResponse(content=choice.content)

        if choice.tool_calls:
            for tc in choice.tool_calls:
                args, error = _parse_tool_arguments(tc.function.arguments)
                agent_response.tool_calls.append(
                    ToolCall(
                        id=tc.id,
                        name=tc.function.name,
                        arguments=args,
                        error=error,
                        extra=_provider_extra(tc),
                    )
                )

        return agent_response


# ---------------------------------------------------------------------------
# Ollama LLM Client — Native SDK (free, local, zero data retention)
# ---------------------------------------------------------------------------

class OllamaLLMClient(LLMClient):  # pragma: no cover
    """
    Native Ollama client using the official `ollama` Python SDK.

    Recommended for institutional environments (universities, public sector)
    where data sovereignty (Zero Data Retention) is mandatory.

    Requires a running Ollama server with the model pulled:
        ollama serve
        ollama pull hf.co/ibm-granite/granite-4.0-h-tiny-GGUF:Q4_K_M   # default model (OLLAMA_MODEL)

    Which models handle the agent's conversations, measured on a 6 GB GPU with
    the chat's prompt and MCP catalog, is in demos/evaluation/ (reproducible
    with scripts/run_evaluation.sh). Models that write their tool calls as
    text are covered by the text recovery of the orchestrator.
    """

    def __init__(
        self,
        model: str | None = None,
        host: str | None = None,
    ) -> None:
        try:
            import ollama as _ollama
            self._ollama = _ollama
        except ImportError as exc:
            raise ImportError(
                "The 'ollama' package is required. Install it with: "
                "pip install ollama"
            ) from exc

        self.model = model or os.getenv("OLLAMA_MODEL", DEFAULT_OLLAMA_MODEL)
        self.host = host or os.getenv("OLLAMA_HOST", "http://localhost:11434")

    def chat(
        self,
        messages: list[dict],
        tools: list[dict] | None = None,
    ) -> AgentResponse:
        """
        Sends messages to Ollama and returns an AgentResponse.

        Converts OpenAI-format tool definitions to Ollama-compatible format
        and maps the response back to the common AgentResponse dataclass.
        """
        import copy
        client = self._ollama.Client(host=self.host, timeout=_request_timeout())

        # Adapt messages: Ollama Python SDK requires function.arguments to be a dict
        ollama_messages = []
        for m in messages:
            m_copy = copy.deepcopy(m)
            if m_copy.get("tool_calls"):
                for tc in m_copy["tool_calls"]:
                    fn = tc.get("function", {})
                    if isinstance(fn.get("arguments"), str):
                        with contextlib.suppress(json.JSONDecodeError):
                            fn["arguments"] = json.loads(fn["arguments"])
            if m_copy.get("role") == "tool" and "name" in m_copy:
                # Ollama links a tool result to its call through "tool_name".
                m_copy["tool_name"] = m_copy.pop("name")
            ollama_messages.append(m_copy)

        # Ollama accepts OpenAI-compatible tool definitions directly
        kwargs: dict = {
            "model": self.model,
            "messages": ollama_messages,
            "options": {"num_predict": _max_tokens()},
        }
        if tools:
            kwargs["tools"] = tools

        response = client.chat(**kwargs)
        message = response.message

        agent_response = AgentResponse(content=message.content or None)

        # Map Ollama tool calls → ToolCall dataclass
        if message.tool_calls:
            for tc in message.tool_calls:
                raw_args = tc.function.arguments
                error = None
                if isinstance(raw_args, str):
                    args, error = _parse_tool_arguments(raw_args)
                else:
                    try:
                        args = dict(raw_args) if raw_args else {}
                    except (TypeError, ValueError):
                        args, error = {}, f"Tool arguments must be a JSON object, got: {raw_args!r}"

                agent_response.tool_calls.append(
                    ToolCall(
                        id=f"ollama_{uuid.uuid4().hex[:8]}",
                        name=tc.function.name,
                        arguments=args,
                        error=error,
                    )
                )

        return agent_response


# ---------------------------------------------------------------------------
# Provider factory (single place where LLM_PROVIDER is interpreted)
# ---------------------------------------------------------------------------

# provider -> (model env var, default model, API key env var, base URL)
_OPENAI_COMPATIBLE: dict[str, tuple[str, str, str, str]] = {
    "openai": ("OPENAI_MODEL", "gpt-4o-mini", "OPENAI_API_KEY", "https://api.openai.com/v1"),
    "gemini": (
        "GEMINI_MODEL", "gemini-3.1-flash-lite", "GEMINI_API_KEY",
        "https://generativelanguage.googleapis.com/v1beta/openai/",
    ),
    "groq": ("GROQ_MODEL", "qwen/qwen3.8-27b", "GROQ_API_KEY", "https://api.groq.com/openai/v1"),
    "mistral": ("MISTRAL_MODEL", "mistral-small-latest", "MISTRAL_API_KEY", "https://api.mistral.ai/v1"),
}
PROVIDERS = ("fake", "ollama", *_OPENAI_COMPATIBLE, "cohere")


def resolve_model(provider: str) -> str:
    """Model name that create_llm_client() will use for `provider`."""
    provider = provider.lower()
    if provider == "ollama":
        return os.getenv("OLLAMA_MODEL", DEFAULT_OLLAMA_MODEL)
    if provider in _OPENAI_COMPATIBLE:
        model_var, default, _, _ = _OPENAI_COMPATIBLE[provider]
        return os.getenv(model_var, default)
    if provider == "cohere":
        return os.getenv("COHERE_MODEL", "cohere/command-r-plus-08-2024")
    return "fake"


def create_llm_client(provider: str | None = None) -> LLMClient:
    """Builds the LLM client selected by `provider` (default: LLM_PROVIDER, else 'fake').

    Raises:
        ValueError: unknown provider or missing API key. A typo must not fall
            back silently to the fake client: the user would believe a real
            model is answering.
    """
    provider = (provider or os.getenv("LLM_PROVIDER") or "fake").strip().lower()
    if provider == "fake":
        return FakeLLMClient()
    if provider == "ollama":
        return OllamaLLMClient(model=resolve_model(provider), host=os.getenv("OLLAMA_HOST"))
    if provider in _OPENAI_COMPATIBLE:
        _, _, key_var, base_url = _OPENAI_COMPATIBLE[provider]
        api_key = os.getenv(key_var, "")
        if not api_key:
            raise ValueError(f"LLM_PROVIDER={provider} requires {key_var} to be set.")
        if provider == "openai":
            base_url = os.getenv("LLM_BASE_URL", base_url)
        return OpenAILLMClient(model=resolve_model(provider), base_url=base_url, api_key=api_key)
    if provider == "cohere":
        if not os.getenv("COHERE_API_KEY"):
            raise ValueError("LLM_PROVIDER=cohere requires COHERE_API_KEY to be set.")
        return LiteLLMClient(model=resolve_model(provider))
    raise ValueError(f"Unknown LLM_PROVIDER '{provider}'. Valid values: {', '.join(PROVIDERS)}.")


# ---------------------------------------------------------------------------
# Agent Orchestrator (ReAct loop)
# ---------------------------------------------------------------------------

class AgentOrchestrator:
    """
    ReAct loop: receives a user message, interacts with the LLM
    and executes tools until a final response is obtained.

    It is 100% LLM provider agnostic thanks to the LLMClient interface.
    """

    def __init__(
        self,
        llm: LLMClient,
        tool_registry: dict | None = None,
        tool_definitions: list | None = None,
    ) -> None:
        self.llm = llm
        self.tool_registry = tool_registry or TOOL_REGISTRY
        self.tool_definitions = tool_definitions or TOOL_DEFINITIONS

    def run(
        self,
        user_message: str,
        history: list[dict],
        max_iterations: int = 5,
    ) -> tuple[str, list[dict]]:
        """
        Processes a user message.

        Args:
            user_message: User text.
            history: Conversation history (mutated in-place).
            max_iterations: Tool-calling iterations limit.

        Returns:
            Tuple (text_response, updated_history).
        """
        import copy
        import os

        history.append({"role": "user", "content": user_message})

        for _ in range(max_iterations):
            # Evaluate reinforcement suffix
            use_suffix = os.getenv("USE_REINFORCEMENT_SUFFIX", "false").lower() == "true"
            chat_history = history

            if use_suffix:
                # We copy the history to avoid modifying the real conversation state
                chat_history = copy.deepcopy(history)
                # Find the last user message and append the suffix
                for msg in reversed(chat_history):
                    if msg["role"] == "user":
                        msg["content"] += (
                            "\n\n[SYSTEM DIRECTIVE: 1) First, explicitly list the parameters you have gathered so far (Project Name, Docker Image, Port). "
                            "2) If any is missing, you MUST NOT invoke the tool; just ask the user for it. "
                            "3) ONLY if you have gathered all three parameters, invoke the tool.]"
                        )
                        break

            response = self.llm.chat(chat_history, self.tool_definitions)
            response.content = _strip_reasoning(response.content)
            if not response.tool_calls:
                recovered, remaining = _recover_text_tool_calls(
                    response.content, self.tool_definitions
                )
                if recovered:
                    response = AgentResponse(content=remaining, tool_calls=recovered)

            # No tool calls -> final response
            if not response.tool_calls:
                history.append({"role": "assistant", "content": response.content})
                return response.content or "", history

            # Register the assistant's response with tool calls
            assistant_msg: dict = {
                "role": "assistant",
                "content": response.content,
                "tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.name,
                            "arguments": json.dumps(tc.arguments),
                        },
                        **tc.extra,
                    }
                    for tc in response.tool_calls
                ],
            }
            history.append(assistant_msg)

            # Execute each tool
            for tc in response.tool_calls:
                fn = self.tool_registry.get(tc.name)
                if fn is None:
                    result = {"error": f"Tool '{tc.name}' not found"}
                elif tc.error:
                    result = {"error": tc.error}
                else:
                    try:
                        result = fn(**tc.arguments)
                    except Exception as exc:
                        result = {"error": str(exc)}

                history.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "name": tc.name,
                    "content": json.dumps(result, ensure_ascii=False),
                })

        # Limit reached
        fallback = "Iteration limit reached. Could you rephrase?"
        history.append({"role": "assistant", "content": fallback})
        return fallback, history
