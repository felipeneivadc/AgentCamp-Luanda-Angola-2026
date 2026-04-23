"""Router do agente de saúde — endpoint principal de chat.

Recebe mensagens do usuário, delega para o Agent Service e retorna
a resposta do agente. É o coração da aplicação.

Fluxo:
    Streamlit → POST /api/chat → Agent Service → LLM ou Motor de Regras → resposta
"""

import logging

from fastapi import APIRouter, HTTPException

from src.api.models.schemas import ChatRequest, ChatResponse
from src.api.services.agent_service import run_agent

logger = logging.getLogger(__name__)

router = APIRouter(tags=["agent"])


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Envia mensagem ao agente e retorna a resposta.

    Request body (JSON):
        - message: str — texto do usuário (ex: "Estou com dor de cabeça")
        - session_id: str | None — ID da sessão (None = nova conversa)

    Response (JSON):
        - reply: str — resposta do agente
        - session_id: str — ID da sessão (novo ou existente)

    Erros:
        - 503: se o agente falhar (sem stack trace para não vazar info sensível)
    """
    try:
        # Delega toda a lógica para o Agent Service
        # O service decide se usa LLM ou motor de regras
        result = await run_agent(request.message, session_id=request.session_id)
        return ChatResponse(reply=result.reply, session_id=result.session_id)
    except Exception:
        # Log interno completo (para debugging), mas resposta genérica ao usuário
        # Boa prática de segurança: nunca expor stack traces ao cliente
        logger.exception("Erro ao processar mensagem")
        raise HTTPException(
            status_code=503,
            detail="Serviço temporariamente indisponível.",
        )
