"""Modelos de dados — dataclasses para a camada de persistência.

Definem a estrutura dos dados armazenados no banco (SQLite/SQL).
Usam dataclasses (padrão Python) em vez de ORM (SQLAlchemy)
para manter o POC simples e fácil de entender.

Nota: No POC atual, a persistência principal é via JSON (tools/functions.py).
Estes modelos estão preparados para migração futura.
"""

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Patient:
    """Paciente cadastrado no sistema."""
    id: str                                           # ex: "P001"
    name: str                                         # ex: "Maria Silva"
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class Assessment:
    """Avaliação de triagem gerada pelo agente."""
    id: str                                           # ex: "A001"
    patient_id: str                                   # FK para Patient.id
    data: str                                         # JSON string com sintomas e classificação
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class Conversation:
    """Mensagem individual de uma conversa."""
    id: str                                           # ex: "C001"
    session_id: str                                   # UUID da sessão
    role: str                                         # "user" ou "assistant"
    content: str                                      # Texto da mensagem
    created_at: datetime = field(default_factory=datetime.now)
