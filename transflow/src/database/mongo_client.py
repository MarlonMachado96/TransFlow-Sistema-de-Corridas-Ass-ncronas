import os
from motor.motor_asyncio import AsyncIOMotorClient
from typing import Optional, List
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class MongoClient:
    def __init__(self):
        mongo_host = os.getenv("MONGO_HOST", "localhost")
        mongo_port = int(os.getenv("MONGO_PORT", "27017"))
        mongo_db = os.getenv("MONGO_DB", "transflow")

        self.client: Optional[AsyncIOMotorClient] = None
        self.db = None
        self.collection_name = "corridas"
        self.connection_string = f"mongodb://{mongo_host}:{mongo_port}/{mongo_db}"

    async def connect(self):
        """Conecta ao MongoDB"""
        try:
            self.client = AsyncIOMotorClient(self.connection_string)
            self.db = self.client[os.getenv("MONGO_DB", "transflow")]
            # Testa a conexão
            await self.client.admin.command('ping')
            logger.info("Conectado ao MongoDB com sucesso")
        except Exception as e:
            logger.error(f"Erro ao conectar ao MongoDB: {e}")
            raise

    async def close(self):
        """Fecha a conexão com o MongoDB"""
        if self.client:
            self.client.close()
            logger.info("Conexão com MongoDB fechada")

    async def criar_corrida(self, corrida_data: dict) -> dict:
        """Cria uma nova corrida no MongoDB"""
        try:
            corrida_data["data_criacao"] = datetime.now()
            result = await self.db[self.collection_name].insert_one(corrida_data)
            corrida_data["_id"] = str(result.inserted_id)
            return corrida_data
        except Exception as e:
            logger.error(f"Erro ao criar corrida: {e}")
            raise

    async def buscar_corrida(self, id_corrida: str) -> Optional[dict]:
        """Busca uma corrida pelo ID"""
        try:
            corrida = await self.db[self.collection_name].find_one({"id_corrida": id_corrida})
            if corrida:
                corrida["_id"] = str(corrida["_id"])
            return corrida
        except Exception as e:
            logger.error(f"Erro ao buscar corrida: {e}")
            raise

    async def listar_corridas(self) -> List[dict]:
        """Lista todas as corridas"""
        try:
            cursor = self.db[self.collection_name].find({})
            corridas = []
            async for corrida in cursor:
                corrida["_id"] = str(corrida["_id"])
                corridas.append(corrida)
            return corridas
        except Exception as e:
            logger.error(f"Erro ao listar corridas: {e}")
            raise

    async def buscar_por_forma_pagamento(self, forma_pagamento: str) -> List[dict]:
        """Busca corridas por forma de pagamento"""
        try:
            cursor = self.db[self.collection_name].find({"forma_pagamento": forma_pagamento})
            corridas = []
            async for corrida in cursor:
                corrida["_id"] = str(corrida["_id"])
                corridas.append(corrida)
            return corridas
        except Exception as e:
            logger.error(f"Erro ao buscar corridas por forma de pagamento: {e}")
            raise

    async def atualizar_ou_criar_corrida(self, corrida_data: dict) -> dict:
        """Atualiza ou cria uma corrida (upsert)"""
        try:
            if "data_criacao" not in corrida_data:
                corrida_data["data_criacao"] = datetime.now()

            await self.db[self.collection_name].update_one(
                {"id_corrida": corrida_data["id_corrida"]},
                {"$set": corrida_data},
                upsert=True
            )
            return corrida_data
        except Exception as e:
            logger.error(f"Erro ao atualizar/criar corrida: {e}")
            raise


# Instância global do cliente
mongo_client = MongoClient()
