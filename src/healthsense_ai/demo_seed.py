"""Carga um cenário sintético na API pública quando o banco está vazio."""

import logging

from sqlalchemy import func, select

from healthsense_ai.config import MQTT_TOPIC
from healthsense_ai.processing import process_payload
from healthsense_ai.simulator import demo_messages
from healthsense_ai.storage import EventAttempt, session_scope

logger = logging.getLogger("healthsense.demo_seed")


def seed_demo_data_if_empty() -> bool:
    """Insere seis eventos sintéticos uma única vez em um banco vazio."""
    with session_scope() as session:
        attempts = session.scalar(select(func.count()).select_from(EventAttempt)) or 0

    if attempts:
        logger.info("DEMO_SEED_SKIPPED existing_attempts=%s", attempts)
        return False

    messages = demo_messages()
    results = [process_payload(event, topic=MQTT_TOPIC) for event in messages]
    processed = sum(result["status"] == "processed" for result in results)
    duplicates = sum(result["status"] == "duplicate" for result in results)
    invalid = sum(result["status"] == "invalid" for result in results)

    if (len(messages), processed, duplicates, invalid) != (6, 4, 1, 1):
        raise RuntimeError(
            "cenário demonstrativo inesperado: "
            f"events={len(messages)} processed={processed} "
            f"duplicates={duplicates} invalid={invalid}"
        )

    logger.info(
        "DEMO_SEED_COMPLETED events=%s processed=%s duplicates=%s invalid=%s",
        len(messages),
        processed,
        duplicates,
        invalid,
    )
    return True
