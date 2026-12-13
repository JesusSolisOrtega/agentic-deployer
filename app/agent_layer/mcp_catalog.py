"""
Conversion between the MCP tool catalog and the agent's tool format.

Shared by the in-process catalog of the server (mcp_server.py) and the MCP
client (mcp_client.py), so the agent sees the same definitions and the same
results whichever way it reaches the tools.
"""

from __future__ import annotations

import json
import typing

from mcp.types import CallToolResult


def _strip_titles(schema: typing.Any) -> typing.Any:
    """Drops the auto-generated `title` keys: noise for the LLM, not information."""
    if isinstance(schema, dict):
        return {k: _strip_titles(v) for k, v in schema.items() if k != "title"}
    if isinstance(schema, list):
        return [_strip_titles(v) for v in schema]
    return schema


def to_openai_tool(tool: typing.Any) -> dict:
    """An MCP `Tool` (name, description, input schema) in OpenAI function-calling format."""
    return {
        "type": "function",
        "function": {
            "name": tool.name,
            "description": tool.description,
            "parameters": _strip_titles(tool.input_schema),
        },
    }


def tool_result_payload(name: str, result: typing.Any) -> typing.Any:
    """
    The value the agent receives for a `tools/call` result: the tool's JSON
    output, or {"error": reason} when the server reports an error (invalid
    arguments, backend failure), so the model can correct its call.
    """
    if not isinstance(result, CallToolResult):
        # Tools here never ask the client for input (elicitation).
        return {"error": f"Tool '{name}' requested interactive input, which is not supported."}
    text = "".join(getattr(block, "text", "") for block in result.content)
    if result.is_error:
        return {"error": text}
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {"result": text}
