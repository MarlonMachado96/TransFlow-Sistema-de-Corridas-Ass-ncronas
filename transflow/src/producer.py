# src/producer.py (CORRIGIDO FINAL - 15/11/2025)
import os
import json
import logging
from typing import Dict, Any
from faststream import FastStream
from faststream.rabbit import RabbitBroker  # CORRETO: .rabbit

logger = logging.getLogger(__name__)


class EventProducer:
    def __init__(self):
        broker_type = os.getenv("BROKER_TYPE", "rabbitmq").lower()

        if broker_type == "kafka":
            # Remova ou comente se não usar Kafka
            raise NotImplementedError("Kafka não está configurado neste ambiente")
            # kafka_host = os.getenv("KAFKA_HOST", "localhost:9092")
            # self.broker = KafkaBroker(kafka_host)
        else:
            rabbitmq_host = os.getenv("RABBITMQ_HOST", "rabbitmq")  # docker name
            rabbitmq_port = int(os.getenv("RABBITMQ_PORT", "5672"))
            rabbitmq_user = os.getenv("RABBITMQ_USER", "guest")
            rabbitmq_pass = os.getenv("RABBITMQ_PASSWORD", "guest")

            self.broker = RabbitBroker(
                f"amqp://{rabbitmq_user}:{rabbitmq_pass}@{rabbitmq_host}:{rabbitmq_port}/"
            )

        self.app = FastStream(self.broker)
        self.topic_name = os.getenv("TOPIC_NAME", "corrida_finalizada")

    async def conectar(self):
        try:
            await self.broker.connect()
            logger.info(f"Conectado ao RabbitMQ com sucesso")
        except Exception as e:
            logger.error(f"Erro ao conectar ao RabbitMQ: {e}")
            raise

    async def desconectar(self):
        try:
            await self.broker.close()
            logger.info("Desconectado do RabbitMQ")
        except Exception as e:
            logger.error(f"Erro ao desconectar: {e}")

    async def publicar_corrida_finalizada(self, dados_corrida: Dict[str, Any]):
        try:
            evento = {
                "id_corrida": dados_corrida["id_corrida"],
                "motorista_nome": dados_corrida["motorista"]["nome"],
                "valor_corrida": dados_corrida["valor_corrida"],
                "corrida_data": dados_corrida
            }

            await self.broker.publish(
                evento,
                self.topic_name
            )

            logger.info(f"Evento publicado: corrida_finalizada - {dados_corrida['id_corrida']}")
            return True
        except Exception as e:
            logger.error(f"Erro ao publicar evento: {e}")
            raise


# Instância global
event_producer = EventProducer()