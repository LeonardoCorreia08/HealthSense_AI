"""Simulador de telemetria ambiental para o HealthSense AI."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import logging
import random
import time
import uuid

import paho.mqtt.client as mqtt

from healthsense_ai.config import (
    MQTT_HOST,
    MQTT_PASSWORD,
    MQTT_PORT,
    MQTT_TLS,
    MQTT_TOPIC,
    MQTT_USERNAME,
    STUDENT_ID,
)
from healthsense_ai.schemas import Metric

logger = logging.getLogger("healthsense.simulator")
ROOMS = ("waiting-room", "nursing-station", "medicine-storage")
UNITS = {
    "temperature": "°C",
    "humidity": "%",
    "co2": "ppm",
    "pm25": "µg/m³",
    "noise": "dB",
    "illuminance": "lux",
}
NORMAL_VALUES = {
    "temperature": (21.5, 23.5),
    "humidity": (40.0, 56.0),
    "co2": (480.0, 850.0),
    "pm25": (4.0, 13.0),
    "noise": (30.0, 54.0),
    "illuminance": (250.0, 520.0),
}


def make_event(metric: str | None = None, room_id: str | None = None, value: float | str | None = None) -> dict:
    selected_metric = metric or random.choice(list(NORMAL_VALUES))
    room = room_id or random.choice(ROOMS)
    low, high = NORMAL_VALUES[selected_metric]
    measured = value if value is not None else round(random.uniform(low, high), 2)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    return {
        "schema_version": "1.0",
        "event_id": f"hs-{STUDENT_ID}-{uuid.uuid4().hex}",
        "student_id": STUDENT_ID,
        "device_id": f"hs-device-{STUDENT_ID}-{room}",
        "room_id": room,
        "metric": selected_metric,
        "value": measured,
        "unit": UNITS[selected_metric],
        "observed_at": now,
    }


def demo_messages() -> list[dict]:
    """4 leituras válidas (uma anômala), a mesma leitura duplicada e 1 inválida."""
    events = [
        make_event("temperature", "waiting-room", 22.4),
        make_event("humidity", "nursing-station", 48.0),
        make_event("co2", "waiting-room", 2500.0),
        make_event("pm25", "medicine-storage", 9.0),
    ]
    duplicate = dict(events[1])  # Mesmo event_id, mesmo conteúdo.
    invalid = make_event("temperature", "nursing-station", "vinte e três")
    return events + [duplicate, invalid]


def connect_publisher() -> mqtt.Client:
    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=f"healthsense-simulator-{STUDENT_ID}-{uuid.uuid4().hex[:8]}",
        protocol=mqtt.MQTTv311,
    )
    if MQTT_USERNAME:
        client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)
    if MQTT_TLS:
        client.tls_set()
    return client


def publish_event(client: mqtt.Client, event: dict, sequence: int) -> None:
    payload = json.dumps(event, ensure_ascii=False, separators=(",", ":"))
    info = client.publish(MQTT_TOPIC, payload=payload, qos=1, retain=False)
    info.wait_for_publish(timeout=15)
    if not info.is_published():
        raise TimeoutError(f"publicação MQTT não confirmada: sequence={sequence}")
    logger.info(
        "PUBLISHED sequence=%s event_id=%s room_id=%s metric=%s qos=1 payload=%s",
        sequence,
        event.get("event_id"),
        event.get("room_id"),
        event.get("metric"),
        payload,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Simulador IoT HealthSense AI")
    parser.add_argument("--once", action="store_true", help="envia 4 válidos, 1 duplicado e 1 inválido")
    parser.add_argument("--interval", type=float, default=5.0, help="intervalo em segundos no modo contínuo")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s [simulator-1619] %(message)s",
    )
    client = connect_publisher()
    logger.info("SIMULATOR_CONNECT host=%s port=%s topic=%s", MQTT_HOST, MQTT_PORT, MQTT_TOPIC)
    client.connect(MQTT_HOST, MQTT_PORT, keepalive=60)
    client.loop_start()
    try:
        deadline = time.monotonic() + 15
        while not client.is_connected() and time.monotonic() < deadline:
            time.sleep(0.1)
        if not client.is_connected():
            raise TimeoutError("broker MQTT não confirmou conexão")

        if args.once:
            messages = demo_messages()
            for sequence, event in enumerate(messages, start=1):
                publish_event(client, event, sequence)
            logger.info("SIMULATOR_FINISHED published=%s student_id=%s", len(messages), STUDENT_ID)
            return

        sequence = 0
        while True:
            sequence += 1
            publish_event(client, make_event(), sequence)
            time.sleep(max(0.5, args.interval))
    finally:
        client.disconnect()
        client.loop_stop()


if __name__ == "__main__":
    main()
