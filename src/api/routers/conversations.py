"""Router de histórico de conversas.

Endpoints somente-leitura (GET) para consultar conversas armazenadas.
Cada conversa está vinculada a um session_id e contém todas as mensagens
(user + assistant) com timestamps.

Dados são lidos de data/conversations.json.
"""

import logging

from fastapi import APIRouter, HTTPException

from src.api.tools.functions import _load_json, get_conversation_history

logger = logging.getLogger(__name__)

router = APIRouter(tags=["conversations"])


@router.get("/conversations")
async def list_conversations():
    """Lista todas as conversas registradas (com todas as mensagens)."""
    return _load_json("conversations.json")


@router.get("/conversations/{session_id}")
async def get_conversation(session_id: str):
    """Retorna histórico completo de uma conversa por session_id."""
    conversation = await get_conversation_history(session_id)
    if not conversation:
        raise HTTPException(status_code=404, detail=f"Conversa {session_id} não encontrada")
    return conversation
