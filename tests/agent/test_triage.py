"""Testes do motor de triagem (F03)."""

import pytest

from src.agent.agent import (
    Phase,
    Urgency,
    TriageSession,
    classify_urgency,
    build_assessment_data,
    process_message,
    _sessions,
)


@pytest.fixture(autouse=True)
def clear_sessions():
    """Limpa sessões entre testes."""
    _sessions.clear()
    yield
    _sessions.clear()


# --- classify_urgency ---


class TestClassifyUrgency:
    def test_emergency_dor_no_peito(self):
        assert classify_urgency(["dor no peito"], []) == Urgency.EMERGENCIA

    def test_emergency_nao_consigo_respirar(self):
        assert classify_urgency(["não consigo respirar"], []) == Urgency.EMERGENCIA

    def test_high_falta_de_ar(self):
        assert classify_urgency(["falta de ar"], []) == Urgency.ALTA

    def test_high_febre_alta(self):
        assert classify_urgency(["febre alta"], []) == Urgency.ALTA

    def test_medium_febre(self):
        assert classify_urgency(["febre"], []) == Urgency.MEDIA

    def test_medium_dor_de_cabeca(self):
        assert classify_urgency(["dor de cabeça"], []) == Urgency.MEDIA

    def test_low_generic(self):
        assert classify_urgency(["coceira no braço"], []) == Urgency.BAIXA

    def test_answers_contribute_to_urgency(self):
        """Respostas de acompanhamento também influenciam a classificação."""
        result = classify_urgency(["mal estar"], ["sim, estou com falta de ar"])
        assert result == Urgency.ALTA


# --- Cenário 1: Coleta de sintomas (perguntas de acompanhamento) ---


class TestSymptomCollection:
    @pytest.mark.asyncio
    async def test_first_message_triggers_followup(self):
        reply, session = await process_message("s1", "Estou com dor de cabeça forte")
        assert session.phase == Phase.COLLECTING
        assert session.questions_asked == 1
        assert "?" in reply  # Faz uma pergunta

    @pytest.mark.asyncio
    async def test_second_message_asks_another_question(self):
        await process_message("s1", "Dor de cabeça forte")
        reply, session = await process_message("s1", "Há 3 horas")
        assert session.questions_asked == 2
        assert "?" in reply  # Ainda perguntando

    @pytest.mark.asyncio
    async def test_minimum_two_followup_questions(self):
        """O agente faz pelo menos 2 perguntas antes de classificar."""
        await process_message("s1", "Dor de cabeça")
        _, session_after_1 = await process_message("s1", "2 horas")
        assert session_after_1.phase == Phase.COLLECTING  # Ainda coletando

        _, session_after_2 = await process_message("s1", "Intensidade 5")
        assert session_after_2.phase == Phase.COMPLETE  # Agora classificou


# --- Cenário 2: Classificação de urgência alta ---


class TestHighUrgencyClassification:
    @pytest.mark.asyncio
    async def test_emergency_symptoms_classified(self):
        await process_message("s2", "Estou com dor no peito e não consigo respirar")
        await process_message("s2", "Começou há 30 minutos")
        reply, session = await process_message("s2", "Sim, estou piorando")
        assert session.urgency == Urgency.EMERGENCIA
        assert "EMERGÊNCIA" in reply or "192" in reply

    @pytest.mark.asyncio
    async def test_high_urgency_recommendation(self):
        await process_message("s3", "Estou com falta de ar e tontura forte")
        await process_message("s3", "1 hora")
        reply, session = await process_message("s3", "Intensidade 8")
        assert session.urgency in (Urgency.ALTA, Urgency.EMERGENCIA)
        assert "pronto-socorro" in reply.lower() or "192" in reply


# --- Cenário 3: Classificação de urgência baixa ---


class TestLowUrgencyClassification:
    @pytest.mark.asyncio
    async def test_low_urgency_symptoms(self):
        await process_message("s4", "Estou com uma coceira leve no braço")
        await process_message("s4", "Desde ontem")
        reply, session = await process_message("s4", "Intensidade 2, sem outras condições")
        assert session.urgency == Urgency.BAIXA
        assert "repouso" in reply.lower() or "leve" in reply.lower()


# --- Critério: nunca fornece diagnóstico ---


class TestNoDiagnosis:
    @pytest.mark.asyncio
    async def test_reply_contains_disclaimer(self):
        await process_message("s5", "Dor de cabeça")
        await process_message("s5", "2 dias")
        reply, _ = await process_message("s5", "Intensidade 4")
        assert "triagem" in reply.lower() or "diagnóstico" in reply.lower()


# --- Critério: avaliação é salva ---


class TestAssessmentPersistence:
    def test_build_assessment_data(self):
        session = TriageSession(
            session_id="s6",
            phase=Phase.COMPLETE,
            symptoms=["dor de cabeça"],
            answers=["2 horas", "intensidade 5"],
            urgency=Urgency.MEDIA,
        )
        data = build_assessment_data(session)
        assert data["urgency"] == "média"
        assert data["symptoms"] == ["dor de cabeça"]
        assert data["answers"] == ["2 horas", "intensidade 5"]
        assert "created_at" in data


# --- Sessão concluída ---


class TestCompletedSession:
    @pytest.mark.asyncio
    async def test_completed_session_informs_user(self):
        await process_message("s7", "Dor leve")
        await process_message("s7", "1 dia")
        await process_message("s7", "Intensidade 2")
        reply, session = await process_message("s7", "Mais uma pergunta")
        assert session.phase == Phase.COMPLETE
        assert "concluída" in reply.lower() or "nova" in reply.lower()
