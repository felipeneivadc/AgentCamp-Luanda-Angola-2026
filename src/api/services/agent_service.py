"""Agent Service — orquestrador central do agente.

Este módulo é o "cérebro" que decide COMO processar cada mensagem:

    1. Se o Azure AI Foundry está configurado → usa o Agent Framework (triagem inteligente)
    2. Se não está configurado → usa o motor de regras (triagem determinística)
    3. Se o Agent Framework falha → automaticamente cai no motor de regras (fallback)

Além de rotear, o service também:
    - Gera session_id para novas conversas (UUID)
    - Persiste o histórico de mensagens (user + assistant) em conversations.json
    - Salva avaliações automáticas quando a triagem é concluída

Fluxo:
    Router (/api/chat) → run_agent() → _run_llm() ou _run_rules() → AgentResult
"""

import logging
import uuid
from dataclasses import dataclass

from src.api.config import settings

logger = logging.getLogger(__name__)


@dataclass
class AgentResult:
    """Resultado retornado pelo agente.

    Attributes:
        reply: Texto de resposta do agente para o usuário.
        session_id: ID da sessão (novo ou existente).
    """
    reply: str
    session_id: str


async def run_agent(message: str, *, session_id: str | None = None) -> AgentResult:
    """Ponto de entrada principal — processa mensagem e retorna resposta.

    Args:
        message: Texto enviado pelo usuário.
        session_id: ID da sessão existente. Se None, gera um novo UUID.

    Returns:
        AgentResult com a resposta e o session_id.
    """
    # Gera novo session_id se não fornecido (primeira mensagem da conversa)
    sid = session_id or str(uuid.uuid4())

    # ── Decide qual motor usar ────────────────────────────────────────
    # settings.llm_configured verifica se AZURE_AI_FOUNDRY_ENDPOINT e
    # AZURE_OPENAI_DEPLOYMENT estão preenchidos no .env
    if settings.llm_configured:
        reply = await _run_llm(sid, message)
    else:
        reply = await _run_rules(sid, message)

    # ── Persiste histórico ─────────────────────────────────────────────
    # Salva ambas as mensagens (user + assistant) em conversations.json
    # para que possam ser consultadas via GET /api/conversations
    from src.api.tools.functions import save_conversation_message

    try:
        await save_conversation_message(sid, "user", message)
        await save_conversation_message(sid, "assistant", reply)
    except Exception:
        # Falha na persistência não deve impedir a resposta ao usuário
        logger.exception("Falha ao persistir histórico para sessão %s", sid)

    return AgentResult(reply=reply, session_id=sid)


async def _run_llm(sid: str, message: str) -> str:
    """Processa mensagem via Microsoft Agent Framework.

    Se o Agent Framework falhar por qualquer razão, automaticamente cai no motor
    de regras como fallback (resiliência).
    """
    from src.agent.llm_agent import chat_with_llm

    try:
        return await chat_with_llm(sid, message)
    except Exception:
        logger.exception("Erro no LLM, fallback para regras")
        return await _run_rules(sid, message)


async def _run_rules(sid: str, message: str) -> str:
    """Processa mensagem via motor de regras (fallback determinístico).

    Além de conduzir a triagem, também salva a avaliação automaticamente
    quando a triagem é concluída (phase == COMPLETE).
    """
    from src.agent.agent import Phase, build_assessment_data, process_message
    from src.api.tools.functions import save_assessment

    reply, session = await process_message(sid, message)

    # Se a triagem foi concluída, salva a avaliação em assessments.json
    if session.phase == Phase.COMPLETE and session.urgency is not None:
        try:
            assessment_data = build_assessment_data(session)
            await save_assessment("P000", assessment_data)  # P000 = paciente anônimo
            logger.info("Avaliação salva para sessão %s", sid)
        except Exception:
            logger.exception("Falha ao salvar avaliação para sessão %s", sid)

    return reply
