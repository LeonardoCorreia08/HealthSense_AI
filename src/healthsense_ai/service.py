"""Inicializa API e consumidor MQTT no mesmo serviço gratuito de demonstração."""

import logging
import threading

import uvicorn

from healthsense_ai.config import API_PORT
from healthsense_ai.consumer import main as consumer_main
from healthsense_ai.storage import init_db


def main() -> None:
    """Executa o consumidor MQTT em segundo plano e a API no processo web."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s [healthsense] %(message)s",
    )
    # Cria as tabelas antes de iniciar o consumidor para evitar a corrida
    # de inicialização entre o worker MQTT e o lifespan da API.
    init_db()
    consumer_thread = threading.Thread(
        target=consumer_main,
        name="healthsense-mqtt-consumer",
        daemon=True,
    )
    consumer_thread.start()
    uvicorn.run(
        "healthsense_ai.api:app",
        host="0.0.0.0",
        port=API_PORT,
    )


if __name__ == "__main__":
    main()
