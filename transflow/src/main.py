# src/main.py (FINAL - 100% FUNCIONAL + NOVO ENDPOINT)
import os
import uuid
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, status
from fastapi.responses import JSONResponse
from typing import List

try:
    from src.models.corrida_model import Corrida, CorridaCreate
    from src.database.mongo_client import mongo_client
    from src.database.redis_client import redis_client
    from src.producer import event_producer
except ImportError:
    from models.corrida_model import Corrida, CorridaCreate
    from database.mongo_client import mongo_client
    from database.redis_client import redis_client
    from producer import event_producer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        await mongo_client.connect()
        await redis_client.connect()
        await event_producer.conectar()

        await redis_client.definir_saldo_inicial("carla", 100.0)
        await redis_client.definir_saldo_inicial("joao", 200.0)

        logger.info("Aplicação iniciada com sucesso")
    except Exception as e:
        logger.error(f"Erro ao iniciar aplicação: {e}")
        raise

    yield

    try:
        await mongo_client.close()
        await redis_client.close()
        await event_producer.desconectar()
        logger.info("Aplicação encerrada")
    except Exception as e:
        logger.error(f"Erro ao encerrar aplicação: {e}")


app = FastAPI(
    title="TransFlow - Sistema de Corridas Assíncronas",
    description="API para gerenciamento de corridas urbanas com processamento assíncrono",
    version="1.0.0",
    lifespan=lifespan
)


@app.get("/")
async def root():
    return {
        "message": "TransFlow - Sistema de Corridas Assíncronas",
        "status": "online",
        "endpoints": {
            "corridas": "/corridas",
            "corrida_por_pagamento": "/corridas/{forma_pagamento}",
            "saldo": "/saldo/{motorista}",
            "healthcheck": "/health",
            "enviar_corrida": "/enviar-corrida"
        }
    }


@app.get("/health", tags=["Health"])
async def health_check():
    mongo_status = "error"
    redis_status = "error"

    try:
        if mongo_client.client:
            await mongo_client.client.admin.command('ping')
            mongo_status = "ok"
    except Exception as e:
        logger.error(f"Healthcheck MongoDB falhou: {e}")

    try:
        if redis_client.redis_client:
            await redis_client.redis_client.ping()
            redis_status = "ok"
    except Exception as e:
        logger.error(f"Healthcheck Redis falhou: {e}")

    overall_status = "ok" if mongo_status == "ok" and redis_status == "ok" else "degraded"

    return {
        "status": overall_status,
        "mongo": mongo_status,
        "redis": redis_status
    }


# === NOVO ENDPOINT: ENVIAR CORRIDA VIA FRONTEND ===
@app.post("/enviar-corrida")
async def enviar_corrida_via_frontend(corrida: dict):
    try:
        # Gera ID único
        id_corrida = str(uuid.uuid4())
        
        # Monta estrutura esperada pelo producer
        corrida_dict = {
            "id_corrida": id_corrida,
            "passageiro": {
                "nome": corrida.get("passageiro_nome", "Anônimo"),
                "id": corrida.get("passageiro_id", "pass_000")
            },
            "motorista": {
                "nome": corrida.get("motorista_nome", "Motorista"),
                "id": corrida.get("motorista_id", "m999")
            },
            "origem": corrida.get("origem", "Não informada"),
            "destino": corrida.get("destino", "Não informado"),
            "valor_corrida": float(corrida.get("valor", 0.0)),
            "forma_pagamento": corrida.get("forma_pagamento", "dinheiro").lower()
        }

        # Usa o producer existente!
        await event_producer.publicar_corrida_finalizada(corrida_dict)
        logger.info(f"Corrida {id_corrida} enviada via frontend → RabbitMQ")

        return {
            "status": "Corrida enviada com sucesso!",
            "id_corrida": id_corrida,
            "message": "Processamento assíncrono iniciado."
        }

    except Exception as e:
        logger.error(f"Erro ao enviar corrida via frontend: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Erro interno: {str(e)}"
        )


@app.post("/corridas", status_code=status.HTTP_201_CREATED)
async def criar_corrida(corrida: CorridaCreate):
    try:
        id_corrida = str(uuid.uuid4())
        corrida_dict = {
            "id_corrida": id_corrida,
            "passageiro": corrida.passageiro.model_dump(),
            "motorista": corrida.motorista.model_dump(),
            "origem": corrida.origem,
            "destino": corrida.destino,
            "valor_corrida": corrida.valor_corrida,
            "forma_pagamento": corrida.forma_pagamento
        }

        await event_producer.publicar_corrida_finalizada(corrida_dict)
        logger.info(f"Corrida {id_corrida} criada e evento publicado")

        return JSONResponse(
            status_code=status.HTTP_201_CREATED,
            content={
                "message": "Corrida criada com sucesso. Evento publicado para processamento assíncrono.",
                "corrida": corrida_dict
            }
        )
    except Exception as e:
        logger.error(f"Erro ao criar corrida: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao criar corrida: {str(e)}"
        )


@app.get("/corridas", response_model=List[Corrida])
async def listar_corridas():
    try:
        corridas = await mongo_client.listar_corridas()
        return corridas
    except Exception as e:
        logger.error(f"Erro ao listar corridas: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao listar corridas: {str(e)}"
        )


@app.get("/corridas/{forma_pagamento}", response_model=List[Corrida])
async def buscar_corridas_por_pagamento(forma_pagamento: str):
    try:
        corridas = await mongo_client.buscar_por_forma_pagamento(forma_pagamento)
        return corridas or []
    except Exception as e:
        logger.error(f"Erro ao buscar corridas por forma de pagamento: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao buscar corridas: {str(e)}"
        )


@app.get("/saldo/{motorista}")
async def obter_saldo(motorista: str):
    try:
        saldo = await redis_client.obter_saldo(motorista)
        return {
            "motorista": motorista,
            "saldo": saldo
        }
    except Exception as e:
        logger.error(f"Erro ao obter saldo: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao obter saldo: {str(e)}"
        )



        