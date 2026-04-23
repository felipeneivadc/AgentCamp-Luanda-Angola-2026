"""Conexão e inicialização do banco de dados SQLite.

Este módulo gerencia a conexão com o banco de dados.
Atualmente usa SQLite (arquivo local em data/app.db) para simplicidade.
Em produção, seria substituído por Azure SQL ou PostgreSQL.

Nota: No POC atual, os dados são persistidos via JSON (tools/functions.py).
Este módulo está preparado para migração futura para SQL.
"""

import sqlite3
from pathlib import Path

from src.api.config import settings

# Garante que a pasta data/ existe
DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)


def get_connection() -> sqlite3.Connection:
    """Retorna conexão SQLite configurada.

    row_factory = sqlite3.Row permite acessar colunas por nome:
        row["id"] em vez de row[0]
    """
    db_path = settings.database_url.replace("sqlite:///", "")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row  # Resultados como dicts
    return conn


def init_db():
    """Cria tabelas se não existirem (migração simples).

    Tabelas:
        - patients: dados cadastrais dos pacientes
        - assessments: avaliações de triagem (vinculadas a paciente)
        - conversations: histórico de mensagens (vinculadas a sessão)
    """
    conn = get_connection()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS patients (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS assessments (
            id TEXT PRIMARY KEY,
            patient_id TEXT NOT NULL,
            data TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (patient_id) REFERENCES patients(id)
        );

        CREATE TABLE IF NOT EXISTS conversations (
            id TEXT PRIMARY KEY,
            session_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    conn.close()
