"""Schemas Pydantic — definem a estrutura de requests e responses da API.

Pydantic valida automaticamente os dados recebidos:
    - Se o campo "message" não vier no JSON, retorna 422 (Unprocessable Entity)
    - Se vier com tipo errado (ex: int em vez de str), também retorna 422

Isso garante que os endpoints sempre recebem dados no formato correto,
sem precisar de validação manual.
"""

from pydantic import BaseModel


class ChatRequest(BaseModel):
    """Request para POST /api/chat.

    Attributes:
        message: Texto enviado pelo usuário (ex: "Estou com dor de cabeça")
        session_id: ID da sessão existente (None = inicia nova conversa)
    """
    message: str
    session_id: str | None = None


class ChatResponse(BaseModel):
    """Response de POST /api/chat.

    Attributes:
        reply: Resposta do agente (texto com orientação de saúde)
        session_id: ID da sessão (para continuar a conversa em mensagens futuras)
    """
    reply: str
    session_id: str


class TTSRequest(BaseModel):
    """Request para POST /api/tts (Text-to-Speech).

    Attributes:
        text: Texto a ser convertido em áudio
    """
    text: str
