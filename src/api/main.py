"""Ponto de entrada da API FastAPI.

Este é o módulo principal que:
1. Cria a instância do FastAPI (o "app")
2. Configura o nível de log
3. Registra todos os routers (endpoints) organizados por domínio

Para rodar:
    uvicorn src.api.main:app --reload --port 8000

Endpoints registrados:
    GET  /health              → Healthcheck
    POST /api/chat            → Conversa com o agente
    POST /api/stt             → Speech-to-Text
    POST /api/tts             → Text-to-Speech
    GET  /api/patients        → Lista pacientes
    GET  /api/assessments     → Lista avaliações
    GET  /api/conversations   → Lista conversas
"""

import logging

from fastapi import FastAPI

from src.api.config import settings
from src.api.routers import agent, assessments, conversations, health, speech

# Configura o logging da aplicação com o nível definido no .env (default: INFO)
logging.basicConfig(level=settings.log_level)

# ── Criação do app FastAPI ──────────────────────────────────────────────────
# O FastAPI gera automaticamente documentação Swagger em /docs
app = FastAPI(
    title="Live Agent Health API",
    description="API do agente de saúde — triagem de sintomas por texto e voz.",
    version="0.1.0",
)

# ── Registro dos Routers ────────────────────────────────────────────────────
# Cada router agrupa endpoints relacionados a um domínio.
# O prefix="/api" adiciona esse prefixo a todas as rotas do router.
#
# Exemplo: router com @router.post("/chat") + prefix="/api" = POST /api/chat

app.include_router(health.router)                          # GET /health
app.include_router(agent.router, prefix="/api")            # POST /api/chat
app.include_router(speech.router, prefix="/api")           # POST /api/stt, /api/tts
app.include_router(assessments.router, prefix="/api")      # GET /api/patients, /api/assessments
app.include_router(conversations.router, prefix="/api")    # GET /api/conversations
