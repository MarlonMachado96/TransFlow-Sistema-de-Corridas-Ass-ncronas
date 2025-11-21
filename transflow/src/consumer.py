# src/consumer.py (CORRIGIDO 100% FUNCIONAL)
import os
import asyncio
import logging
from faststream import FastStream
from faststream.rabbit import RabbitBroker  # CORRETO: .rabbit
from faststream.kafka import KafkaBroker
try:
    from src.database.mongo_client import mongo_client
    from src.database.redis_client import redis_client
except ImportError:
    from database.mongo_client import mongo_client
    from database.redis_client import redis_client

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuração do broker
broker_type = os.getenv("BROKER_TYPE", "rabbitmq").lower()

if broker_type == "kafka":
    kafka_host = os.getenv("KAFKA_HOST", "localhost:9092")
    broker = KafkaBroker(kafka_host)
else:
    rabbitmq_host = os.getenv("RABBITMQ_HOST", "rabbitmq")
    rabbitmq_port = int(os.getenv("RABBITMQ_PORT", "5672"))
    rabbitmq_user = os.getenv("RABBITMQ_USER", "guest")
    rabbitmq_pass = os.getenv("RABBITMQ_PASSWORD", "guest")
    
    broker = RabbitBroker(
        f"amqp://{rabbitmq_user}:{rabbitmq_pass}@{rabbitmq_host}:{rabbitmq_port}/"
    )

app = FastStream(broker)
topic_name = os.getenv("TOPIC_NAME", "corrida_finalizada")


@app.on_startup
async def startup():
    """Inicializa conexões com bancos de dados"""
    try:
        await mongo_client.connect()
        await redis_client.connect()
        logger.info("Consumer iniciado com sucesso")
    except Exception as e:
        logger.error(f"Erro ao iniciar consumer: {e}")
        raise


@app.on_shutdown
async def shutdown():
    """Fecha conexões ao encerrar"""
    try:
        await mongo_client.close()
        await redis_client.close()
        logger.info("Consumer encerrado")
    except Exception as e:
        logger.error(f"Erro ao encerrar consumer: {e}")


@broker.subscriber(topic_name)
async def processar_corrida_finalizada(evento: dict):
    """Processa evento de corrida finalizada"""
    try:
        logger.info(f"Recebido evento: {evento}")
        
        id_corrida = evento.get("id_corrida")
        motorista_nome = evento.get("motorista_nome")
        valor_corrida = evento.get("valor_corrida")
        corrida_data = evento.get("corrida_data")
        
        if not all([id_corrida, motorista_nome, valor_corrida, corrida_data]):
            logger.error("Evento incompleto ou inválido")
            return
        
        # 1. Atualizar saldo do motorista no Redis (atomicamente)
        novo_saldo = await redis_client.atualizar_saldo(motorista_nome, valor_corrida)
        logger.info(f"Saldo do motorista {motorista_nome} atualizado para: {novo_saldo}")
        
        # 2. Registrar/atualizar corrida no MongoDB
        corrida_registrada = await mongo_client.atualizar_ou_criar_corrida(corrida_data)
        logger.info(f"Corrida {id_corrida} registrada/atualizada no MongoDB")
        
        logger.info(f"Processamento concluído para corrida {id_corrida}")
        
    except Exception as e:
        logger.error(f"Erro ao processar evento: {e}")
        raise


if __name__ == "__main__":
    # FastStream já gerencia o loop
    asyncio.run(app.run())