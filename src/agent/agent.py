"""Motor de triagem baseado em regras (Fallback).

Este módulo implementa a triagem de sintomas SEM usar LLM (inteligência artificial).
É um sistema determinístico que:

1. Conduz uma conversa estruturada (coleta sintomas → faz perguntas → classifica)
2. Detecta palavras-chave nos sintomas para classificar urgência
3. Retorna recomendações padronizadas com base na classificação

QUANDO É USADO?
    - Quando o Azure OpenAI NÃO está configurado (sem API key no .env)
    - Quando o LLM falha (fallback automático via agent_service.py)
    - Ideal para desenvolvimento local e testes (não precisa de Azure)

FLUXO DA CONVERSA (máquina de estados):
    GREETING → COLLECTING → CLASSIFYING → COMPLETE

    1. GREETING: Paciente envia primeira mensagem com sintomas
    2. COLLECTING: Agente faz perguntas de acompanhamento (mínimo 2)
    3. CLASSIFYING: Analisa palavras-chave e classifica urgência
    4. COMPLETE: Retorna recomendação e encerra a triagem

Pronto para ser substituído pelo Microsoft Agent Framework + Azure AI Foundry.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum


# ── Fases da triagem ──────────────────────────────────────────────────────────
# Cada sessão de triagem passa por estas fases em sequência.

class Phase(str, Enum):
    """Fases da máquina de estados da triagem."""
    GREETING = "greeting"        # Aguardando primeira mensagem do paciente
    COLLECTING = "collecting"    # Coletando informações via perguntas
    CLASSIFYING = "classifying"  # Classificando urgência (estado transitório)
    COMPLETE = "complete"        # Triagem finalizada


class Urgency(str, Enum):
    """Níveis de urgência da triagem."""
    BAIXA = "baixa"              # 🟢 Sintomas leves — autocuidado
    MEDIA = "média"              # 🟡 Agendar consulta em dias
    ALTA = "alta"                # 🔴 Pronto-socorro em horas
    EMERGENCIA = "emergência"    # ⚠️ SAMU (192) imediatamente


# ── Palavras-chave para detecção de urgência ──────────────────────────────────
# O motor varre o texto do paciente procurando estas palavras.
# A ordem de verificação é: EMERGÊNCIA > ALTA > MÉDIA > BAIXA (default).

EMERGENCY_KEYWORDS = {
    "dor no peito", "dor torácica", "não consigo respirar", "desmaio",
    "desmaiando", "convulsão", "sangramento intenso", "lábios roxos",
    "lábios arroxeados", "perda de consciência", "infarto",
    "pressão muito alta", "paralisia", "derrame", "avc",
}

HIGH_KEYWORDS = {
    "falta de ar", "dificuldade para respirar", "febre alta",
    "febre acima de 39", "vômito com sangue", "dor intensa",
    "visão turva", "confusão mental", "dor abdominal forte",
    "tontura forte", "palpitação",
}

MEDIUM_KEYWORDS = {
    "febre", "dor de cabeça", "náusea", "enjoo", "vômito",
    "diarreia", "dor nas costas", "dor muscular", "tosse persistente",
    "chiado no peito", "formigamento", "cansaço excessivo",
    "falta de apetite", "tontura", "dor de barriga", "dor de estômago",
    "dor de garganta", "dor no corpo", "tosse", "gripe", "resfriado",
    "alergia", "inchaço", "mal estar",
}

# Todas as keywords de sintomas combinadas (para detectar se a mensagem contém sintomas)
ALL_SYMPTOM_KEYWORDS = EMERGENCY_KEYWORDS | HIGH_KEYWORDS | MEDIUM_KEYWORDS

# Indicadores de queixa — frases que sinalizam que o paciente está relatando algo,
# mesmo que o sintoma específico não esteja nas keywords.
COMPLAINT_INDICATORS = {
    "estou com", "estou sentindo", "sinto", "tenho sentido", "tenho tido",
    "está doendo", "tá doendo", "me dói", "dói muito", "dói quando",
    "me incomoda", "não consigo", "passei mal", "não estou bem",
    "estou mal", "me sinto mal", "piorou", "começou a doer",
}

# Padrões de saudação/apresentação (sem relato de sintomas)
GREETING_PATTERNS = {
    "olá", "ola", "oi", "bom dia", "boa tarde", "boa noite", "hello", "hi",
    "meu nome é", "meu nome e", "me chamo", "eu sou", "prazer",
    "tudo bem", "como vai", "e aí", "e ai",
}


def _is_greeting_only(text: str) -> bool:
    """Verifica se o texto é apenas uma saudação/apresentação, sem sintomas."""
    normalized = text.lower().strip()
    # Se contém qualquer keyword de sintomas, NÃO é só saudação
    if any(keyword in normalized for keyword in ALL_SYMPTOM_KEYWORDS):
        return False
    # Se contém indicadores de queixa, NÃO é só saudação
    if any(indicator in normalized for indicator in COMPLAINT_INDICATORS):
        return False
    # Verifica se bate com padrões de saudação
    return any(pattern in normalized for pattern in GREETING_PATTERNS)

# ── Perguntas de acompanhamento ──────────────────────────────────────────────
# O agente faz no mínimo 2 perguntas antes de classificar a urgência.
# Inspiradas em protocolos reais de triagem (Manchester Triage System).

FOLLOWUP_QUESTIONS = [
    "Há quanto tempo esses sintomas começaram?",
    "De 0 a 10, qual a intensidade do desconforto?",
    "Você tem alguma condição de saúde pré-existente (diabetes, hipertensão, etc.)?",
    "Está tomando alguma medicação atualmente?",
    "Os sintomas pioraram nas últimas horas?",
]

# ── Recomendações por nível de urgência ──────────────────────────────────────
# Mensagens padronizadas retornadas ao final da triagem.

RECOMMENDATIONS = {
    Urgency.EMERGENCIA: (
        "⚠️ **EMERGÊNCIA** — Por favor, ligue imediatamente para o SAMU (192) "
        "ou vá ao pronto-socorro mais próximo. Não aguarde."
    ),
    Urgency.ALTA: (
        "🔴 **Urgência alta** — Recomendo procurar um pronto-socorro nas próximas horas. "
        "Esses sintomas precisam de avaliação médica presencial."
    ),
    Urgency.MEDIA: (
        "🟡 **Urgência média** — Agende uma consulta médica nos próximos dias. "
        "Se os sintomas piorarem, procure atendimento imediato."
    ),
    Urgency.BAIXA: (
        "🟢 **Urgência baixa** — Os sintomas parecem leves. Recomendo repouso, "
        "hidratação e observação. Se persistirem por mais de 3 dias, procure um médico."
    ),
}


# ── Sessão de triagem ────────────────────────────────────────────────────────

@dataclass
class TriageSession:
    """Estado de uma sessão de triagem.

    Cada conversa com o agente cria uma TriageSession que rastreia:
    - Em que fase está (greeting, collecting, complete)
    - Sintomas coletados e respostas às perguntas
    - Quantas perguntas já foram feitas
    - Classificação de urgência (quando completa)
    """
    session_id: str
    phase: Phase = Phase.GREETING
    symptoms: list[str] = field(default_factory=list)
    answers: list[str] = field(default_factory=list)
    questions_asked: int = 0
    urgency: Urgency | None = None
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


# Store de sessões em memória (dict simples — suficiente para POC/demo)
# Em produção, seria Redis ou banco de dados
_sessions: dict[str, TriageSession] = {}


def get_or_create_session(session_id: str) -> TriageSession:
    """Recupera sessão existente ou cria uma nova."""
    if session_id not in _sessions:
        _sessions[session_id] = TriageSession(session_id=session_id)
    return _sessions[session_id]


# ── Classificação de urgência ────────────────────────────────────────────────

def classify_urgency(symptoms: list[str], answers: list[str]) -> Urgency:
    """Classifica urgência com base em palavras-chave nos sintomas e respostas.

    Algoritmo simples de prioridade:
        1. Varre texto por keywords de EMERGÊNCIA → retorna EMERGENCIA
        2. Varre por keywords de urgência ALTA → retorna ALTA
        3. Varre por keywords de urgência MÉDIA → retorna MEDIA
        4. Se nenhuma keyword encontrada → retorna BAIXA (default)

    Args:
        symptoms: Lista de sintomas reportados pelo paciente.
        answers: Lista de respostas às perguntas de acompanhamento.

    Returns:
        Nível de urgência (Urgency enum).
    """
    # Junta tudo em um texto único e normaliza para lowercase
    all_text = " ".join(symptoms + answers).lower()

    # Verifica na ordem de maior → menor urgência
    for keyword in EMERGENCY_KEYWORDS:
        if keyword in all_text:
            return Urgency.EMERGENCIA

    for keyword in HIGH_KEYWORDS:
        if keyword in all_text:
            return Urgency.ALTA

    for keyword in MEDIUM_KEYWORDS:
        if keyword in all_text:
            return Urgency.MEDIA

    return Urgency.BAIXA


def _get_next_question(session: TriageSession) -> str:
    """Retorna a próxima pergunta de acompanhamento da lista."""
    idx = session.questions_asked
    if idx < len(FOLLOWUP_QUESTIONS):
        return FOLLOWUP_QUESTIONS[idx]
    return FOLLOWUP_QUESTIONS[-1]  # Repete a última se exceder


# ── Processamento de mensagens (máquina de estados) ──────────────────────────

async def process_message(session_id: str, message: str) -> tuple[str, TriageSession]:
    """Processa uma mensagem do usuário e avança o estado da triagem.

    Esta é a função principal do motor de regras. Ela implementa a máquina
    de estados que conduz a conversa de triagem:

        GREETING → COLLECTING (faz 2+ perguntas) → COMPLETE (classifica)

    Args:
        session_id: Identificador único da conversa.
        message: Texto enviado pelo paciente.

    Returns:
        Tupla (resposta_texto, sessão_atualizada).
    """
    session = get_or_create_session(session_id)

    # ── Fase 1: GREETING ─────────────────────────────────────────────────
    # Primeira mensagem — verifica se contém sintomas ou é apenas saudação
    if session.phase == Phase.GREETING:
        if _is_greeting_only(message):
            # Saudação ou apresentação sem sintomas → pedir descrição
            return (
                f"Olá! 👋 Sou o agente de saúde e estou aqui para te ajudar.\n\n"
                f"Por favor, me conte: **como você está se sentindo? Tem algum sintoma?**"
            ), session
        else:
            # Paciente relatou algo (sintomas ou queixa) → avança para coleta
            session.symptoms.append(message)
            session.phase = Phase.COLLECTING
            question = _get_next_question(session)
            session.questions_asked += 1
            return (
                f"Entendi. Vou te ajudar com isso. Preciso de mais algumas informações.\n\n"
                f"**{question}**"
            ), session

    # ── Fase 2: COLLECTING ───────────────────────────────────────────────
    # Coleta respostas e faz perguntas de acompanhamento (mínimo 2)
    elif session.phase == Phase.COLLECTING:
        session.answers.append(message)

        # Precisa de pelo menos 2 perguntas antes de classificar
        if session.questions_asked < 2:
            question = _get_next_question(session)
            session.questions_asked += 1
            return f"Obrigado pela informação.\n\n**{question}**", session

        # Após 2+ perguntas → classifica e finaliza
        session.phase = Phase.CLASSIFYING
        session.urgency = classify_urgency(session.symptoms, session.answers)
        session.phase = Phase.COMPLETE

        recommendation = RECOMMENDATIONS[session.urgency]
        summary = (
            f"Com base nos sintomas que você relatou, a triagem indica:\n\n"
            f"{recommendation}\n\n"
            f"**Sintomas relatados:** {', '.join(session.symptoms)}\n"
            f"**Classificação:** {session.urgency.value}\n\n"
            f"⚕️ *Lembre-se: esta é apenas uma triagem inicial, não um diagnóstico. "
            f"Consulte sempre um profissional de saúde.*"
        )

        return summary, session

    # ── Fase 3: COMPLETE ─────────────────────────────────────────────────
    # Triagem já finalizada — informa o paciente
    elif session.phase == Phase.COMPLETE:
        return (
            "Sua triagem já foi concluída. Se quiser fazer uma nova avaliação, "
            "inicie uma nova conversa. Posso ajudar com mais alguma dúvida?"
        ), session

    return "Não entendi. Pode descrever seus sintomas?", session


# ── Helpers ──────────────────────────────────────────────────────────────────

def build_assessment_data(session: TriageSession) -> dict:
    """Constrói os dados da avaliação para persistência.

    Chamado pelo agent_service quando a triagem é concluída,
    para salvar o resultado em assessments.json.
    """
    return {
        "symptoms": session.symptoms,
        "answers": session.answers,
        "urgency": session.urgency.value if session.urgency else None,
        "recommendation": RECOMMENDATIONS.get(session.urgency, ""),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
