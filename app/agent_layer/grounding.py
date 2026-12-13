"""
Grounding check for the assistant's final reply.

Small models sometimes announce that a request "has been registered" or quote a
request ID although no tool was called, or copy the example ID from the system
prompt. In a HITL workflow that is the worst failure: the researcher believes a
request is queued when it is not. This check is deterministic and runs after the
LLM: every request ID quoted in the reply must come from a tool result or from
the user, and a registration claim requires a request that the backend accepted.
"""

from __future__ import annotations

import json
import re

_REQUEST_ID = re.compile(r"\b[a-f0-9]{8}\b")
_REGISTRATION_CLAIM = re.compile(
    r"\b(registrad[ao]s?|tramitad[ao]|he (?:solicitado|tramitado|enviado|creado)|"
    r"en tr[aá]mite|PENDING_APPROVAL)\b",
    re.IGNORECASE,
)

# Sentences that describe what will happen ("una vez registrada", "cuando se
# tramite", "si la apruebas") are not claims about the current state.
_PROSPECTIVE = re.compile(
    r"\b(una vez|cuando|en cuanto|tras|despu[eé]s de que|si|se registrar[aá]|podr[aá]s?)\b",
    re.IGNORECASE,
)
_SENTENCE_END = re.compile(r"(?<=[.!?:])\s+|\n+")

UNKNOWN_ID_WARNING = (
    "⚠️ **Aviso del sistema:** el identificador {ids} no corresponde a ninguna solicitud "
    "registrada en esta conversación. No se ha tramitado ninguna solicitud con ese identificador."
)
NO_REQUEST_WARNING = (
    "⚠️ **Aviso del sistema:** todavía no se ha registrado ninguna solicitud en esta conversación. "
    "Cuando se registre, recibirás un identificador de seguimiento."
)


def _tool_results(history: list[dict]) -> list[dict]:
    results = []
    for message in history:
        if message.get("role") != "tool":
            continue
        try:
            data = json.loads(message.get("content") or "{}")
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict):
            results.append(data)
    return results


def ground_reply(reply: str, history: list[dict]) -> str:
    """Returns `reply`, followed by a warning if it is not backed by the conversation."""
    if not reply:
        return reply
    results = _tool_results(history)
    known_ids = {str(r["id"]) for r in results if r.get("id")}
    for message in history:
        if message.get("role") == "user":
            known_ids.update(_REQUEST_ID.findall(message.get("content") or ""))

    unknown = [i for i in dict.fromkeys(_REQUEST_ID.findall(reply)) if i not in known_ids]
    if unknown:
        ids = ", ".join(f"`{i}`" for i in unknown)
        return f"{reply}\n\n{UNKNOWN_ID_WARNING.format(ids=ids)}"

    registered = any(r.get("status") == "PENDING_APPROVAL" for r in results)
    if not registered and _claims_registration(reply):
        return f"{reply}\n\n{NO_REQUEST_WARNING}"
    return reply


def _claims_registration(reply: str) -> bool:
    return any(
        _REGISTRATION_CLAIM.search(sentence) and not _PROSPECTIVE.search(sentence)
        for sentence in _SENTENCE_END.split(reply)
    )
