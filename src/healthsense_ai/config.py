"""Configuração centralizada por variáveis de ambiente."""

import os
import re


def _student_id() -> str:
    value = os.getenv("STUDENT_ID", "1619").strip()
    if not re.fullmatch(r"\d{4}", value):
        raise ValueError("STUDENT_ID deve conter exatamente quatro dígitos.")
    return value


STUDENT_ID = _student_id()
APP_NAME = "HealthSense AI"
APP_VERSION = "1.0.0"
DEVICE_PREFIX = f"hs-device-{STUDENT_ID}"
MQTT_HOST = os.getenv("MQTT_HOST", "mqtt")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_USERNAME = os.getenv("MQTT_USERNAME", "")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD", "")
MQTT_TLS = os.getenv("MQTT_TLS", "false").lower() == "true"
MQTT_TOPIC = os.getenv("MQTT_TOPIC", f"healthsense/{STUDENT_ID}/telemetry")
MQTT_CLIENT_ID = os.getenv("MQTT_CLIENT_ID", f"healthsense-consumer-{STUDENT_ID}")
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./data/healthsense_ai.db",
)
ANOMALY_CONTAMINATION = float(os.getenv("ANOMALY_CONTAMINATION", "0.03"))
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("PORT", os.getenv("API_PORT", "8080")))
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
