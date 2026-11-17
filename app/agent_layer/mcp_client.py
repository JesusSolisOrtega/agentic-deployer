"""
MCP client of the conversational agent (the chat is an MCP host).

The agent reaches the deployment tools through the Model Context Protocol, like
any other MCP client (Claude Code, Claude Desktop, the MCP Inspector): it
discovers them with `tools/list` and calls them with `tools/call`. The same
server, with the same validation, serves every client.

Transports (MCP_TRANSPORT):
  stdio      Default. The client launches `python -m app.agent_layer.mcp_server`
             as a child process and talks JSON-RPC over its stdin/stdout.
  http       Streamable HTTP to an MCP server running as its own service
             (MCP_SERVER_URL, default http://127.0.0.1:8100/mcp), with an
             optional OAuth bearer token (MCP_AUTH_TOKEN). This is the
             production topology: the server scales and is secured on its own.
  inprocess  No protocol: the server's tools are called in the same process.
             For tests and offline evaluation; same catalog and validation.

`ToolGateway.tool_definitions` and `ToolGateway.tool_registry` are what
AgentOrchestrator needs, whichever transport is used.
"""

from __future__ import annotations

import asyncio
import contextlib
import os
import sys
import threading
import typing
from concurrent.futures import Future
from dataclasses import dataclass, field
from pathlib import Path

import httpx2
from mcp import Client
from mcp.client.stdio import StdioServerParameters
from mcp.client.streamable_http import streamable_http_client

from app.agent_layer.mcp_catalog import to_openai_tool, tool_result_payload

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SERVER_URL = "http://127.0.0.1:8100/mcp"
TRANSPORTS = ("stdio", "http", "inprocess")

ToolFunction = typing.Callable[..., typing.Any]


@dataclass
class ToolGateway:
    """Tools available to the agent, and how they are reached."""

    transport: str
    tool_definitions: list[dict]
    tool_registry: dict[str, ToolFunction]
    endpoint: str = ""
    _close: typing.Callable[[], None] = field(default=lambda: None, repr=False)

    def close(self) -> None:
        self._close()


class MCPSession:
    """
    A persistent MCP client session usable from synchronous code.

    The session lives in a dedicated thread with its own event loop: one task
    opens the client and keeps it open (anyio requires the same task to enter
    and exit it), and the synchronous methods submit requests to that loop.
    """

    def __init__(self, server: typing.Any, *, timeout_seconds: float = 120.0) -> None:
        self._server = server
        self._timeout = timeout_seconds
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._loop.run_forever, name="mcp-client", daemon=True)
        self._client: Client | None = None
        self._ready: Future[None] = Future()
        self._stop: asyncio.Event | None = None
        self._owner: Future[None] | None = None

    def start(self) -> MCPSession:
        self._thread.start()
        self._owner = asyncio.run_coroutine_threadsafe(self._hold_session(), self._loop)
        try:
            self._ready.result(timeout=self._timeout)
        except BaseException:
            self.close()
            raise
        return self

    async def _hold_session(self) -> None:
        self._stop = asyncio.Event()
        try:
            async with Client(self._server, read_timeout_seconds=self._timeout) as client:
                self._client = client
                self._ready.set_result(None)
                await self._stop.wait()
        except BaseException as exc:
            if not self._ready.done():
                self._ready.set_exception(exc)
            raise
        finally:
            self._client = None

    def _submit(self, coro: typing.Coroutine[typing.Any, typing.Any, typing.Any]) -> typing.Any:
        return asyncio.run_coroutine_threadsafe(coro, self._loop).result(timeout=self._timeout)

    def list_tools(self) -> list[typing.Any]:
        assert self._client is not None, "session not started"
        return list(self._submit(self._client.list_tools()).tools)

    def call_tool(self, name: str, arguments: dict[str, typing.Any]) -> typing.Any:
        if self._client is None:
            return {"error": "The connection with the MCP server is closed."}
        try:
            result = self._submit(self._client.call_tool(name, arguments))
        except Exception as exc:  # transport or protocol failure: the agent must know
            return {"error": f"MCP call to '{name}' failed: {type(exc).__name__}: {exc}"}
        return tool_result_payload(name, result)

    def close(self) -> None:
        if self._stop is not None and self._loop.is_running():
            self._loop.call_soon_threadsafe(self._stop.set)
            if self._owner is not None:
                with contextlib.suppress(BaseException):  # closing: nothing left to report to
                    self._owner.result(timeout=10)
        if self._loop.is_running():
            self._loop.call_soon_threadsafe(self._loop.stop)
        self._thread.join(timeout=5)


def _stdio_server() -> StdioServerParameters:
    # The SDK passes only a minimal environment to the child: give it what it needs.
    env = {
        key: value
        for key, value in os.environ.items()
        if key in ("PATH", "HOME", "LANG", "BACKEND_URL", "SYSTEMROOT") or key.startswith("LC_")
    }
    env["PYTHONPATH"] = str(PROJECT_ROOT)
    return StdioServerParameters(
        command=sys.executable,
        args=["-m", "app.agent_layer.mcp_server"],
        env=env,
        cwd=str(PROJECT_ROOT),
    )


def _http_server(url: str, token: str | None) -> typing.Any:
    headers = {"Authorization": f"Bearer {token}"} if token else None
    http_client = httpx2.AsyncClient(headers=headers, timeout=httpx2.Timeout(30.0, read=300.0))
    return streamable_http_client(url, http_client=http_client)


def _gateway_from_session(transport: str, endpoint: str, session: MCPSession) -> ToolGateway:
    definitions = [to_openai_tool(tool) for tool in session.list_tools()]

    def entry(name: str) -> ToolFunction:
        def call(**arguments: typing.Any) -> typing.Any:
            return session.call_tool(name, arguments)

        call.__name__ = name
        return call

    registry = {d["function"]["name"]: entry(d["function"]["name"]) for d in definitions}
    return ToolGateway(transport, definitions, registry, endpoint, session.close)


def create_tool_gateway(transport: str | None = None) -> ToolGateway:
    """Connects to the MCP server with the configured transport (MCP_TRANSPORT, default stdio)."""
    transport = (transport or os.getenv("MCP_TRANSPORT") or "stdio").strip().lower()
    if transport == "inprocess":
        from app.agent_layer.mcp_server import TOOL_DEFINITIONS, TOOL_REGISTRY

        return ToolGateway("inprocess", TOOL_DEFINITIONS, TOOL_REGISTRY)
    if transport == "stdio":
        session = MCPSession(_stdio_server()).start()
        return _gateway_from_session("stdio", "python -m app.agent_layer.mcp_server", session)
    if transport == "http":
        url = os.getenv("MCP_SERVER_URL", DEFAULT_SERVER_URL).strip()
        session = MCPSession(_http_server(url, os.getenv("MCP_AUTH_TOKEN") or None)).start()
        return _gateway_from_session("http", url, session)
    raise ValueError(f"Unknown MCP_TRANSPORT '{transport}'. Use one of: {', '.join(TRANSPORTS)}.")
