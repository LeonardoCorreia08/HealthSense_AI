"""Carga um cenário sintético na API pública quando o banco está vazio."""

import logging

from sqlalchemy import func, select

from healthsense_ai.config import MQTT_TOPIC
from healthsense_ai.processing import process_payload
from healthsense_ai.simulator import demo_messages
from healthsense_ai.storage import EventAttempt, session_scope

logger = logging.getLogger("healthsense.demo_seed")


def seed_demo_data_if_empty() -> bool:
    """Insere o cenário acadêmico uma única vez em um banco vazio."""
    with session_scope() as session:
        attempts = session.scalar(select(func.count()).select_from(EventAttempt)) or 0

    if attempts:
        logger.info("DEMO_SEED_SKIPPED existing_attempts=%s", attempts)
        return False

    messages = demo_messages()
    for event in messages:
        process_payload(event, topic=MQTT_TOPIC)

    logger.info("DEMO_SEED_COMPLETED events=%s", len(messages))
    return True
