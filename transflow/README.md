# TransFlow – Sistema de Corridas Assíncronas

Sistema de backend para gerenciamento de corridas urbanas com processamento assíncrono, utilizando MongoDB, Redis e RabbitMQ/Kafka com FastStream.

## 🏗️ Arquitetura

O sistema TransFlow utiliza uma arquitetura baseada em mensageria assíncrona:

- **FastAPI**: API REST para cadastro e consulta de corridas
- **MongoDB**: Persistência de dados das corridas
- **Redis**: Controle de saldo dos motoristas (com operações atômicas)
- **RabbitMQ/Kafka**: Sistema de mensageria para processamento assíncrono
- **FastStream**: Framework para integração com o broker

## 📋 Pré-requisitos

- Docker e Docker Compose instalados
- Python 3.11+ (para desenvolvimento local)

## 🚀 Instalação

### Opção 1: Docker Compose (Recomendado)

1. Clone o repositório ou navegue até o diretório do projeto:
```bash
cd transflow
```

2. Execute o docker-compose para subir todos os serviços:
```bash
docker-compose up --build
```

Isso irá iniciar:
- MongoDB na porta 27017
- Redis na porta 6379
- RabbitMQ na porta 5672 (management UI na porta 15672)
- API FastAPI na porta 8000
- Consumer FastStream para processar eventos

### Opção 2: Desenvolvimento Local

1. Instale as dependências:
```bash
pip install -r requirements.txt
```

2. Configure as variáveis de ambiente no arquivo `.env`

3. Certifique-se de que MongoDB, Redis e RabbitMQ estão rodando

4. Execute a API:
```bash
python -m src.main
```

5. Em outro terminal, execute o consumer:
```bash
python -m src.consumer
```

## 🔧 Variáveis de Ambiente

O sistema utiliza as seguintes variáveis de ambiente (definidas no `.env` ou `docker-compose.yml`):

```env
# MongoDB
MONGO_HOST=localhost
MONGO_PORT=27017
MONGO_DB=transflow

# Redis
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0

# RabbitMQ
RABBITMQ_HOST=localhost
RABBITMQ_PORT=5672
RABBITMQ_USER=guest
RABBITMQ_PASSWORD=guest

# Kafka (alternativa)
KAFKA_HOST=localhost:9092

# Configuração do Broker
BROKER_TYPE=rabbitmq  # ou kafka
TOPIC_NAME=corrida_finalizada

# Porta da API
PORT=8000
```

## 📚 Documentação da API

Após iniciar o sistema, acesse a documentação interativa:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 🎯 Endpoints Disponíveis

### 1. Criar Corrida
```http
POST /corridas
Content-Type: application/json

{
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
```

**Resposta:**
```json
{
  "message": "Corrida criada com sucesso. Evento publicado para processamento assíncrono.",
  "corrida": {
    "id_corrida": "uuid-gerado",
    ...
  }
}
```

### 2. Listar Todas as Corridas
```http
GET /corridas
```

### 3. Buscar Corridas por Forma de Pagamento
```http
GET /corridas/{forma_pagamento}
```

Exemplo:
```http
GET /corridas/DigitalCoin
```

### 4. Consultar Saldo do Motorista
```http
GET /saldo/{motorista}
```

Exemplo:
```http
GET /saldo/carla
```

**Resposta:**
```json
{
  "motorista": "carla",
  "saldo": 135.50
}
```

### 5. Health Check
```http
GET /health
```

## 🔄 Fluxo de Processamento

1. **Cliente faz POST /corridas**: A API recebe os dados da corrida e gera um ID único
2. **Evento publicado**: O producer publica um evento "corrida_finalizada" no RabbitMQ/Kafka
3. **Consumer processa**: O consumer FastStream recebe o evento e:
   - Atualiza o saldo do motorista no Redis (atomicamente com `INCRBYFLOAT`)
   - Registra/atualiza a corrida no MongoDB
4. **Confirmação**: O processamento é feito de forma assíncrona e independente

## 🧪 Testes

### Criar uma corrida (curl)
```bash
curl -X POST "http://localhost:8000/corridas" \
  -H "Content-Type: application/json" \
  -d '{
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
  }'
```

### Listar corridas
```bash
curl http://localhost:8000/corridas
```

### Consultar saldo
```bash
curl http://localhost:8000/saldo/carla
```

### Buscar por forma de pagamento
```bash
curl http://localhost:8000/corridas/DigitalCoin
```

## 📊 Monitoramento

### RabbitMQ Management UI
- Acesse: http://localhost:15672
- Usuário: `guest`
- Senha: `guest`

Aqui você pode:
- Visualizar filas e mensagens
- Monitorar o tráfego de eventos
- Verificar conexões e canais

### Logs dos Containers
```bash
# Logs da API
docker logs transflow-app

# Logs do Consumer
docker logs transflow-consumer

# Logs do MongoDB
docker logs transflow-mongo

# Logs do Redis
docker logs transflow-redis

# Logs do RabbitMQ
docker logs transflow-rabbitmq
```

## 🛠️ Estrutura do Projeto

```
transflow/
├── src/
│   ├── main.py                # FastAPI principal (rotas e endpoints)
│   ├── producer.py            # Publica eventos no broker
│   ├── consumer.py            # Consome eventos e atualiza Redis e MongoDB
│   ├── database/
│   │   ├── mongo_client.py    # Conexão com MongoDB
│   │   └── redis_client.py    # Conexão com Redis
│   └── models/
│       └── corrida_model.py   # Estrutura dos documentos MongoDB
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── .env
└── README.md
```

## 🔒 Operações Atômicas

O sistema garante atomicidade nas operações de saldo através do comando `INCRBYFLOAT` do Redis, que é uma operação atômica nativa, evitando condições de corrida.

## 🐛 Troubleshooting

### Erro de conexão com MongoDB
- Verifique se o container está rodando: `docker ps`
- Verifique os logs: `docker logs transflow-mongo`

### Erro de conexão com Redis
- Teste a conexão: `docker exec -it transflow-redis redis-cli ping`
- Deve retornar `PONG`

### Erro de conexão com RabbitMQ
- Acesse o management UI em http://localhost:15672
- Verifique se a fila está criada

### Consumer não processa eventos
- Verifique os logs: `docker logs transflow-consumer`
- Certifique-se de que o consumer está conectado ao mesmo broker que o producer

## 📝 Notas Técnicas

- **Atomicidade**: O Redis utiliza `INCRBYFLOAT` para operações atômicas no saldo
- **Idempotência**: O MongoDB faz upsert baseado no `id_corrida`
- **Resiliência**: Todos os serviços têm healthchecks e restart automático
- **Escalabilidade**: O consumer pode ser escalado horizontalmente

## 👨‍💻 Desenvolvido por

Sistema desenvolvido para gerenciamento de corridas urbanas com processamento assíncrono.

## 📄 Licença

Este projeto é um protótipo educacional.

