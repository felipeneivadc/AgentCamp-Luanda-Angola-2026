"""Testes de consulta de dados do paciente via function calling (F06).

Testa as tools do Agent Framework e a integração com chat_with_llm.
As tools são funções Python puras, testáveis diretamente.
A função chat_with_llm é testada com mock do Agent Framework.
"""

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.agent.llm_agent import (
    _sessions,
    chat_with_llm,
    get_patient_info,
    list_patients,
    save_assessment,
    get_conversation_history,
)


@pytest.fixture(autouse=True)
def clear_state():
    """Limpa estado entre testes."""
    _sessions.clear()
    yield
    _sessions.clear()


# --- Cenário 3: Tools retornam dados corretos ---


class TestToolFunctions:
    """Testa as funções de tool diretamente (sem LLM)."""

    def test_get_patient_info_existing(self):
        """get_patient_info retorna dados do paciente existente."""
        result = json.loads(get_patient_info("P001"))
        assert result["id"] == "P001"
        assert "name" in result
        assert "assessments" in result

    def test_get_patient_info_not_found(self):
        """get_patient_info retorna erro para paciente inexistente."""
        result = json.loads(get_patient_info("P999"))
        assert "error" in result

    def test_list_patients_returns_list(self):
        """list_patients retorna lista com resumo de pacientes."""
        result = json.loads(list_patients())
        assert isinstance(result, list)
        assert len(result) > 0
        for p in result:
            assert "id" in p
            assert "name" in p
            assert "age" in p
            assert "conditions" in p

    def test_save_assessment_creates_record(self, tmp_path, monkeypatch):
        """save_assessment cria um novo registro de avaliação."""
        # Usa arquivo temporário para não alterar dados reais
        test_file = tmp_path / "assessments.json"
        test_file.write_text("[]")

        def mock_load(filename):
            return json.loads(test_file.read_text())

        def mock_save(filename, data):
            test_file.write_text(json.dumps(data))

        monkeypatch.setattr("src.agent.llm_agent.save_assessment.__wrapped__", None, raising=False)
        with patch("src.api.tools.functions._load_json", side_effect=mock_load), \
             patch("src.api.tools.functions._save_json", side_effect=mock_save):
            result = json.loads(save_assessment(
                patient_id="P001",
                symptoms="dor de cabeça",
                urgency="média",
                recommendation="Agendar consulta",
            ))

        assert result["saved"] is True
        assert result["id"].startswith("A")

    def test_get_conversation_history_not_found(self):
        """get_conversation_history retorna erro para sessão inexistente."""
        result = json.loads(get_conversation_history("nonexistent-session"))
        assert "error" in result


# --- Cenário 1 & 2: Agente invoca tools via Agent Framework ---


class TestAgentFrameworkIntegration:
    """Testa chat_with_llm com mock do Agent Framework."""

    @pytest.mark.asyncio
    async def test_chat_returns_response(self):
        """chat_with_llm retorna resposta textual do agente."""
        mock_result = MagicMock()
        mock_result.text = "Olá, como posso ajudar?"

        mock_agent = AsyncMock()
        mock_agent.create_session.return_value = MagicMock()
        mock_agent.run.return_value = mock_result

        with patch("src.agent.llm_agent._get_agent", return_value=mock_agent):
            result = await chat_with_llm("sess-test", "Oi")

        assert result == "Olá, como posso ajudar?"
        mock_agent.run.assert_called_once()

    @pytest.mark.asyncio
    async def test_session_reused_for_same_id(self):
        """Sessão é reutilizada para o mesmo session_id (multi-turn)."""
        mock_result = MagicMock()
        mock_result.text = "Resposta"

        mock_session = MagicMock()
        mock_agent = AsyncMock()
        mock_agent.create_session.return_value = mock_session
        mock_agent.run.return_value = mock_result

        with patch("src.agent.llm_agent._get_agent", return_value=mock_agent):
            await chat_with_llm("sess-1", "Mensagem 1")
            await chat_with_llm("sess-1", "Mensagem 2")

        # create_session é chamado apenas 1 vez (reutiliza)
        mock_agent.create_session.assert_called_once()
        assert mock_agent.run.call_count == 2

    @pytest.mark.asyncio
    async def test_different_sessions_for_different_ids(self):
        """Sessões diferentes são criadas para session_ids diferentes."""
        mock_result = MagicMock()
        mock_result.text = "Resposta"

        mock_agent = AsyncMock()
        mock_agent.create_session.return_value = MagicMock()
        mock_agent.run.return_value = mock_result

        with patch("src.agent.llm_agent._get_agent", return_value=mock_agent):
            await chat_with_llm("sess-a", "Oi")
            await chat_with_llm("sess-b", "Oi")

        assert mock_agent.create_session.call_count == 2

    @pytest.mark.asyncio
    async def test_fallback_on_empty_response(self):
        """Retorna mensagem padrão se o agente retornar None."""
        mock_result = MagicMock()
        mock_result.text = None

        mock_agent = AsyncMock()
        mock_agent.create_session.return_value = MagicMock()
        mock_agent.run.return_value = mock_result

        with patch("src.agent.llm_agent._get_agent", return_value=mock_agent):
            result = await chat_with_llm("sess-test", "Oi")

        assert "não consegui" in result.lower()
