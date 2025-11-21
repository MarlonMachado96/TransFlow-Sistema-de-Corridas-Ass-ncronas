from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class Passageiro(BaseModel):
    nome: str
    telefone: str


class Motorista(BaseModel):
    nome: str
    nota: float = Field(..., ge=0, le=5)  # Nota entre 0 e 5


class Corrida(BaseModel):
    id_corrida: str
    passageiro: Passageiro
    motorista: Motorista
    origem: str
    destino: str
    valor_corrida: float = Field(..., gt=0)  # Valor positivo
    forma_pagamento: str
    data_criacao: Optional[datetime] = Field(default_factory=datetime.now)

    class Config:
        json_schema_extra = {
            "example": {
                "id_corrida": "abc123",
                "passageiro": {
                    "nome": "João",
                    "telefone": "99999-1111"
                },
                "motorista": {
                    "nome": "Carla",
                    "nota": 4.8
                },
                "origem": "Centro",
                "destino": "Inoã",
                "valor_corrida": 35.50,
                "forma_pagamento": "DigitalCoin"
            }
        }


class CorridaCreate(BaseModel):
    passageiro: Passageiro
    motorista: Motorista
    origem: str
    destino: str
    valor_corrida: float = Field(..., gt=0)
    forma_pagamento: str


class EventoCorridaFinalizada(BaseModel):
    id_corrida: str
    motorista_nome: str
    valor_corrida: float
    corrida_data: dict
