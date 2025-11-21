import os
import redis.asyncio as redis
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class RedisClient:
    def __init__(self):
        redis_host = os.getenv("REDIS_HOST", "localhost")
        redis_port = int(os.getenv("REDIS_PORT", "6379"))
        redis_db = int(os.getenv("REDIS_DB", "0"))

        self.redis_client: Optional[redis.Redis] = None
        self.connection_string = {
            "host": redis_host,
            "port": redis_port,
            "db": redis_db,
            "decode_responses": True
        }

    async def connect(self):
        """Conecta ao Redis"""
        try:
            self.redis_client = redis.Redis(**self.connection_string)
            await self.redis_client.ping()
            logger.info("Conectado ao Redis com sucesso")
        except Exception as e:
            logger.error(f"Erro ao conectar ao Redis: {e}")
            raise

    async def close(self):
        """Fecha a conexão com o Redis"""
        if self.redis_client:
            await self.redis_client.close()
            logger.info("Conexão com Redis fechada")

    async def obter_saldo(self, motorista_nome: str) -> float:
        """Obtém o saldo de um motorista"""
        try:
            saldo = await self.redis_client.get(f"saldo:{motorista_nome.lower()}")
            if saldo is None:
                return 0.0
            return float(saldo)
        except Exception as e:
            logger.error(f"Erro ao obter saldo: {e}")
            raise

    async def atualizar_saldo(self, motorista_nome: str, valor: float) -> float:
        """Atualiza o saldo de um motorista de forma atômica"""
        try:
            chave = f"saldo:{motorista_nome.lower()}"
            # Operação atômica
            novo_saldo = await self.redis_client.incrbyfloat(chave, valor)
            # Garantir que saldo não fique negativo
            if novo_saldo < 0:
                await self.redis_client.set(chave, 0)
                return 0.0
            logger.info(f"Saldo do motorista {motorista_nome} atualizado: {novo_saldo}")
            return novo_saldo
        except Exception as e:
            logger.error(f"Erro ao atualizar saldo: {e}")
            raise

    async def definir_saldo_inicial(self, motorista_nome: str, valor: float):
        """Define um saldo inicial para um motorista"""
        try:
            chave = f"saldo:{motorista_nome.lower()}"
            await self.redis_client.set(chave, valor)
            logger.info(f"Saldo inicial definido para {motorista_nome}: {valor}")
        except Exception as e:
            logger.error(f"Erro ao definir saldo inicial: {e}")
            raise


# Instância global do cliente
redis_client = RedisClient()
