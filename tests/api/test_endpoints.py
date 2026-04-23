from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from src.api.main import app

client = TestClient(app)


def test_healthcheck():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


# --- Cenário 1: Mensagem simples ---


def test_chat_returns_reply_and_session_id():
    """POST /api/chat aceita mensagem e retorna reply + session_id."""
    response = client.post(
        "/api/chat", json={"message": "Estou com dor de cabeça"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "reply" in data
    assert "session_id" in data
    assert len(data["reply"]) > 0
    assert len(data["session_id"]) > 0


# --- Cenário 2: Continuidade de sessão ---


def test_session_id_preserved_across_requests():
    """Sessão é reutilizada em mensagens consecutivas."""
    r1 = client.post("/api/chat", json={"message": "Estou com dor de cabeça"})
    assert r1.status_code == 200
    session_id = r1.json()["session_id"]
    assert session_id

    r2 = client.post(
        "/api/chat",
        json={"message": "A dor é na testa", "session_id": session_id},
    )
    assert r2.status_code == 200
    assert r2.json()["session_id"] == session_id


def test_new_session_id_when_none_provided():
    """Cada requisição sem session_id gera um novo."""
    r1 = client.post("/api/chat", json={"message": "Olá"})
    r2 = client.post("/api/chat", json={"message": "Tudo bem?"})
    assert r1.json()["session_id"] != r2.json()["session_id"]


# --- Cenário 3: API indisponível ---


def test_returns_503_when_service_fails():
    """Erro no serviço retorna 503 sem stack trace."""
    with patch(
        "src.api.routers.agent.run_agent",
        new_callable=AsyncMock,
        side_effect=Exception("Service unavailable"),
    ):
        response = client.post("/api/chat", json={"message": "Olá"})
        assert response.status_code == 503
        data = response.json()
        assert "detail" in data
        assert "Traceback" not in response.text
