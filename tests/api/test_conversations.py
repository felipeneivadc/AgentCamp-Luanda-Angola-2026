"""Testes de histórico de conversas (F05)."""

from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.api.tools.functions import DATA_DIR, _load_json, _save_json
from src.agent.agent import _sessions as triage_sessions

client = TestClient(app)

CONVERSATIONS_FILE = DATA_DIR / "conversations.json"


@pytest.fixture(autouse=True)
def backup_data():
    """Faz backup dos dados antes e restaura depois de cada teste."""
    backup_c = _load_json("conversations.json")
    backup_a = _load_json("assessments.json")
    triage_sessions.clear()
    yield
    _save_json("conversations.json", backup_c)
    _save_json("assessments.json", backup_a)
    triage_sessions.clear()


# --- Cenário 1: Persistir mensagens ---


class TestPersistMessages:
    def test_messages_persisted_after_chat(self):
        """Mensagens user + assistant são salvas com session_id, role, content, timestamp."""
        with patch("src.api.services.agent_service.settings") as mock_settings:
            mock_settings.llm_configured = False

            r = client.post("/api/chat", json={"message": "Olá, estou com dor"})
            assert r.status_code == 200
            session_id = r.json()["session_id"]

        conv = next(
            (c for c in _load_json("conversations.json") if c["session_id"] == session_id),
            None,
        )
        assert conv is not None
        assert len(conv["messages"]) == 2

        user_msg = conv["messages"][0]
        assert user_msg["role"] == "user"
        assert user_msg["content"] == "Olá, estou com dor"
        assert "timestamp" in user_msg

        assistant_msg = conv["messages"][1]
        assert assistant_msg["role"] == "assistant"
        assert "timestamp" in assistant_msg

    def test_second_message_appends_to_same_conversation(self):
        """Segunda mensagem no mesmo session_id é adicionada à mesma conversa."""
        with patch("src.api.services.agent_service.settings") as mock_settings:
            mock_settings.llm_configured = False

            r1 = client.post("/api/chat", json={"message": "Dor de cabeça"})
            session_id = r1.json()["session_id"]

            client.post("/api/chat", json={
                "message": "Há 2 horas",
                "session_id": session_id,
            })

        conv = next(
            (c for c in _load_json("conversations.json") if c["session_id"] == session_id),
            None,
        )
        assert conv is not None
        # 2 interactions = 4 messages (2 user + 2 assistant)
        assert len(conv["messages"]) == 4
        assert conv["messages"][0]["role"] == "user"
        assert conv["messages"][1]["role"] == "assistant"
        assert conv["messages"][2]["role"] == "user"
        assert conv["messages"][3]["role"] == "assistant"

    def test_original_conversations_not_corrupted(self):
        """Conversas originais (C001-C003) permanecem intactas após novo chat."""
        with patch("src.api.services.agent_service.settings") as mock_settings:
            mock_settings.llm_configured = False
            client.post("/api/chat", json={"message": "Teste"})

        conversations = _load_json("conversations.json")
        original_ids = [c["id"] for c in conversations if c["id"] in ("C001", "C002", "C003")]
        assert len(original_ids) == 3


# --- Cenário 2: Recuperar contexto ao reconectar ---


class TestRetrieveConversation:
    def test_get_conversation_by_session_id(self):
        """GET /api/conversations/{session_id} retorna dados corretos."""
        response = client.get("/api/conversations/sess-001")
        assert response.status_code == 200
        data = response.json()
        assert data["session_id"] == "sess-001"
        assert len(data["messages"]) > 0
        assert data["messages"][0]["role"] == "user"

    def test_get_conversation_not_found(self):
        """GET /api/conversations/{session_id} retorna 404 para session_id inexistente."""
        response = client.get("/api/conversations/sess-inexistente")
        assert response.status_code == 404

    def test_list_conversations(self):
        """GET /api/conversations retorna lista de conversas."""
        response = client.get("/api/conversations")
        assert response.status_code == 200
        conversations = response.json()
        assert isinstance(conversations, list)
        assert len(conversations) >= 3

    def test_new_message_on_existing_session_appends(self):
        """Reconectar com session_id existente adiciona mensagens ao histórico."""
        with patch("src.api.services.agent_service.settings") as mock_settings:
            mock_settings.llm_configured = False

            # Primeira mensagem cria conversa
            r1 = client.post("/api/chat", json={"message": "Dor no peito"})
            sid = r1.json()["session_id"]

            # Reconecta com mesmo session_id
            r2 = client.post("/api/chat", json={
                "message": "Faz 1 hora",
                "session_id": sid,
            })
            assert r2.status_code == 200

        # Verifica via endpoint
        resp = client.get(f"/api/conversations/{sid}")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["messages"]) == 4
        assert data["session_id"] == sid
