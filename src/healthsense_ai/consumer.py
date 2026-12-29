"""Consumidor MQTT com ACK manual após commit no PostgreSQL."""

import logging
import ssl
import time

import paho.mqtt.client as mqtt

from healthsense_ai.config import (
    MQTT_CLIENT_ID,
    MQTT_HOST,
    MQTT_PASSWORD,
    MQTT_PORT,
    MQTT_TLS,
    MQTT_TOPIC,
    MQTT_USERNAME,
    STUDENT_ID,
)
from healthsense_ai.processing import process_payload

logger = logging.getLogger("healthsense.consumer")


def build_client() -> mqtt.Client:
    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=MQTT_CLIENT_ID,
        clean_session=False,
        protocol=mqtt.MQTTv311,
        manual_ack=True,
    )
    if MQTT_USERNAME:
        client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)
    if MQTT_TLS:
        client.tls_set(cert_reqs=ssl.CERT_REQUIRED, tls_version=ssl.PROTOCOL_TLS_CLIENT)
    client.reconnect_delay_set(min_delay=1, max_delay=30)

    def on_connect(client, userdata, flags, reason_code, properties):
        if reason_code != 0:
            logger.error("MQTT_CONNECT_REJECTED reason=%s", reason_code)
            return
        result, _message_id = client.subscribe(MQTT_TOPIC, qos=1)
        if result == mqtt.MQTT_ERR_SUCCESS:
            logger.info(
                "MQTT_SUBSCRIBED student_id=%s topic=%s qos=1 persistent_session=true",
                STUDENT_ID,
                MQTT_TOPIC,
            )
        else:
            logger.error("MQTT_SUBSCRIBE_FAILED result=%s", result)

    def on_message(client, userdata, message):
        try:
            result = process_payload(message.payload, topic=message.topic)
            # process_payload retorna somente depois que a transação SQL foi commitada.
            if message.qos >= 1:
                ack_result = client.ack(message.mid, message.qos)
                if ack_result != mqtt.MQTT_ERR_SUCCESS:
                    raise RuntimeError(f"falha ao enviar ACK MQTT: {ack_result}")
            logger.info(
                "EVENT_ACKED event_id=%s status=%s qos=%s mid=%s anomaly=%s severity=%s",
                result.get("event_id") or "unknown",
                result["status"],
                message.qos,
                message.mid,
                result.get("anomaly", False),
                result.get("severity", "n/a"),
            )
        except Exception:
            # Sem ACK: encerra a conexão. Com sessão persistente e QoS 1 o broker
            # poderá entregar novamente a mensagem que não recebeu PUBACK.
            logger.exception("PROCESSING_FAILED_NO_ACK topic=%s mid=%s", message.topic, message.mid)
            client.disconnect()

    client.on_connect = on_connect
    client.on_message = on_message
    return client


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s [consumer-%(name)s] %(message)s",
    )
    logger.info(
        "CONSUMER_START student_id=%s broker=%s:%s tls=%s",
        STUDENT_ID,
        MQTT_HOST,
        MQTT_PORT,
        MQTT_TLS,
    )
    client = build_client()
    while True:
        try:
            client.connect(MQTT_HOST, MQTT_PORT, keepalive=60)
            # loop_forever retorna se a callback desconectar sem ACK; a conexão
            # é restabelecida para receber a mensagem pendente novamente.
            client.loop_forever(retry_first_connection=True)
        except KeyboardInterrupt:
            logger.info("CONSUMER_STOP_REQUESTED")
            client.disconnect()
            break
        except Exception:
            logger.exception("MQTT_CONNECTION_ERROR; retry in 3 seconds")
            time.sleep(3)


if __name__ == "__main__":
    main()
