from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from src.api.main import app

client = TestClient(app)


# --- Cenário 1: STT ---


def test_stt_returns_transcription():
    """POST /api/stt retorna transcrição do áudio."""
    mock_audio = b"fake-wav-data"
    with patch(
        "src.api.routers.speech.speech_to_text",
        new_callable=AsyncMock,
        return_value="Estou com febre",
    ):
        response = client.post(
            "/api/stt",
            files={"audio": ("test.wav", mock_audio, "audio/wav")},
        )
        assert response.status_code == 200
        assert response.json() == {"text": "Estou com febre"}


def test_stt_rejects_unsupported_format():
    """POST /api/stt rejeita formato de áudio não suportado."""
    response = client.post(
        "/api/stt",
        files={"audio": ("test.txt", b"not-audio", "text/plain")},
    )
    assert response.status_code == 415


def test_stt_returns_501_when_not_configured():
    """POST /api/stt retorna 501 quando Azure Speech não está configurado."""
    with patch(
        "src.api.routers.speech.speech_to_text",
        new_callable=AsyncMock,
        side_effect=NotImplementedError("Azure Speech não configurado"),
    ):
        response = client.post(
            "/api/stt",
            files={"audio": ("test.wav", b"fake", "audio/wav")},
        )
        assert response.status_code == 501


def test_stt_returns_503_on_service_error():
    """POST /api/stt retorna 503 em erro de serviço."""
    with patch(
        "src.api.routers.speech.speech_to_text",
        new_callable=AsyncMock,
        side_effect=RuntimeError("STT falhou"),
    ):
        response = client.post(
            "/api/stt",
            files={"audio": ("test.wav", b"fake", "audio/wav")},
        )
        assert response.status_code == 503


# --- Cenário 2: TTS ---


def test_tts_returns_audio():
    """POST /api/tts retorna áudio WAV."""
    fake_audio = b"\x00" * 100
    with patch(
        "src.api.routers.speech.text_to_speech",
        new_callable=AsyncMock,
        return_value=fake_audio,
    ):
        response = client.post("/api/tts", json={"text": "Olá, como posso ajudar?"})
        assert response.status_code == 200
        assert response.headers["content-type"] == "audio/wav"
        assert len(response.content) == 100


def test_tts_returns_501_when_not_configured():
    """POST /api/tts retorna 501 quando Azure Speech não está configurado."""
    with patch(
        "src.api.routers.speech.text_to_speech",
        new_callable=AsyncMock,
        side_effect=NotImplementedError("Azure Speech não configurado"),
    ):
        response = client.post("/api/tts", json={"text": "Olá"})
        assert response.status_code == 501


def test_tts_returns_503_on_service_error():
    """POST /api/tts retorna 503 em erro de serviço."""
    with patch(
        "src.api.routers.speech.text_to_speech",
        new_callable=AsyncMock,
        side_effect=RuntimeError("TTS falhou"),
    ):
        response = client.post("/api/tts", json={"text": "Olá"})
        assert response.status_code == 503
