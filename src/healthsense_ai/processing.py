"""Validação, persistência, idempotência e DLQ para eventos MQTT."""

from __future__ import annotations

import json
import logging
from typing import Any

from pydantic import ValidationError

from healthsense_ai.ai_engine import score_anomaly
from healthsense_ai.schemas import TelemetryEvent
from healthsense_ai.storage import Alert, DeadLetter, EventAttempt, Reading, session_scope

logger = logging.getLogger("healthsense.processing")


def _raw_text(payload: bytes | str | dict) -> str:
    if isinstance(payload, bytes):
        return payload.decode("utf-8", errors="replace")
    if isinstance(payload, str):
        return payload
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


def _extract_event_id(value: Any) -> str | None:
    if isinstance(value, dict) and isinstance(value.get("event_id"), str):
        return value["event_id"][:128]
    return None


def process_payload(payload: bytes | str | dict, topic: str = "") -> dict:
    """Processa e confirma a transação antes de retornar ao consumidor MQTT.

    O chamador só deve enviar PUBACK depois do retorno desta função. Qualquer
    exceção do banco é propagada para que a mensagem permaneça sem ACK e possa
    ser entregue novamente pelo broker.
    """
    raw = _raw_text(payload)
    decoded = None
    parse_error = None
    try:
        decoded = json.loads(raw)
        event = TelemetryEvent.model_validate(decoded)
        validation_error = None
    except json.JSONDecodeError as exc:
        event = None
        validation_error = f"JSON inválido: {exc.msg}"
    except ValidationError as exc:
        event = None
        errors = exc.errors(include_url=False)
        validation_error = "; ".join(
            f"{'.'.join(str(part) for part in item['loc'])}: {item['msg']}"
            for item in errors[:5]
        )
    except (TypeError, ValueError) as exc:
        event = None
        validation_error = f"payload inválido: {exc}"

    event_id = event.event_id if event else _extract_event_id(decoded)
    if validation_error:
        status = "invalid"
        with session_scope() as session:
            attempt = EventAttempt(
                event_id=event_id,
                status=status,
                detail=validation_error,
                raw_payload=raw,
            )
            session.add(attempt)
            session.flush()
            session.add(
                DeadLetter(
                    event_id=event_id,
                    topic=topic,
                    reason=validation_error,
                    raw_payload=raw,
                )
            )
        logger.warning("DLQ event_id=%s reason=%s", event_id or "unknown", validation_error)
        return {
            "status": status,
            "event_id": event_id,
            "reason": validation_error,
            "ack_safe": True,
        }

    assert event is not None
    with session_scope() as session:
        attempt = EventAttempt(
            event_id=event.event_id,
            status="pending",
            detail="",
            raw_payload=raw,
        )
        session.add(attempt)
        session.flush()

        existing = session.get(Reading, event.event_id)
        if existing is not None:
            attempt.status = "duplicate"
            attempt.detail = "event_id já persistido; repetição ignorada"
            result = {
                "status": "duplicate",
                "event_id": event.event_id,
                "reason": attempt.detail,
                "ack_safe": True,
            }
        else:
            ai_result = score_anomaly(event.metric.value, event.value)
            session.add(
                Reading(
                    event_id=event.event_id,
                    student_id=event.student_id,
                    device_id=event.device_id,
                    room_id=event.room_id,
                    metric=event.metric.value,
                    value=event.value,
                    unit=event.unit,
                    observed_at=event.observed_at,
                    anomaly=ai_result["anomaly"],
                    anomaly_score=ai_result["score"],
                    severity=ai_result["severity"],
                )
            )
            attempt.status = "processed"
            attempt.detail = "leitura persistida e avaliada pelo Isolation Forest"
            if ai_result["anomaly"]:
                session.add(
                    Alert(
                        event_id=event.event_id,
                        room_id=event.room_id,
                        metric=event.metric.value,
                        value=event.value,
                        unit=event.unit,
                        severity=ai_result["severity"],
                        anomaly_score=ai_result["score"],
                        message=(
                            f"Anomalia ambiental detectada em {event.room_id}: "
                            f"{event.metric.value}={event.value} {event.unit}"
                        ),
                    )
                )
            result = {
                "status": "processed",
                "event_id": event.event_id,
                "anomaly": ai_result["anomaly"],
                "anomaly_score": ai_result["score"],
                "severity": ai_result["severity"],
                "ack_safe": True,
            }

    # A sessão e a transação foram concluídas (COMMIT) antes de chegar aqui.
    return result

