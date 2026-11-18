"""Tests for the deterministic grounding check of the assistant's reply."""

from __future__ import annotations

import json

import pytest

from app.agent_layer.grounding import NO_REQUEST_WARNING, ground_reply


def _tool(result: dict) -> dict:
    return {"role": "tool", "tool_call_id": "c1", "name": "t", "content": json.dumps(result)}


PENDING = _tool({"id": "3f2a9c1b", "status": "PENDING_APPROVAL", "message": "ok"})


def test_reply_backed_by_tool_result_is_unchanged() -> None:
    reply = "He registrado tu solicitud. **ID:** `3f2a9c1b`"
    assert ground_reply(reply, [{"role": "user", "content": "WordPress"}, PENDING]) == reply


def test_invented_id_is_flagged() -> None:
    reply = "Tu solicitud ha sido registrada. **ID:** `abc12345`"
    grounded = ground_reply(reply, [{"role": "user", "content": "Web para un congreso"}])
    assert grounded.startswith(reply)
    assert "`abc12345` no corresponde" in grounded


def test_id_given_by_the_user_is_accepted() -> None:
    reply = "La solicitud `7d1e0a22` está pendiente de aprobación."
    history = [{"role": "user", "content": "¿Cómo va la solicitud 7d1e0a22?"}]
    assert ground_reply(reply, history) == reply


def test_registration_claim_without_request_is_flagged() -> None:
    reply = "¡Listo! Tu web ha sido registrada y un técnico la revisará."
    grounded = ground_reply(reply, [{"role": "user", "content": "Quiero una web"}])
    assert grounded.endswith(NO_REQUEST_WARNING)


def test_rejected_request_does_not_count_as_registered() -> None:
    rejected = _tool({"detail": {"message": "The intent violates security policies", "violations": ["x"]}})
    grounded = ground_reply("Tu solicitud ha sido registrada.", [rejected])
    assert grounded.endswith(NO_REQUEST_WARNING)


def test_plain_questions_are_unchanged() -> None:
    reply = "¿Cómo se llama el congreso?"
    assert ground_reply(reply, []) == reply


def test_empty_reply() -> None:
    assert ground_reply("", []) == ""


@pytest.mark.parametrize(
    "reply",
    [
        "Dime el nombre del congreso. Recuerda que, una vez registrada, un técnico la revisará.",
        "Cuando quede registrada te daré el identificador.",
        "Si me confirmas el nombre, la solicitud quedará tramitada en minutos.",
    ],
)
def test_prospective_sentences_are_not_claims(reply: str) -> None:
    assert ground_reply(reply, [{"role": "user", "content": "Necesito una web."}]) == reply


def test_claim_next_to_a_prospective_sentence_is_still_flagged() -> None:
    reply = "He creado tu solicitud. Cuando la aprueben, te avisaré."
    assert NO_REQUEST_WARNING in ground_reply(reply, [{"role": "user", "content": "Una web."}])
