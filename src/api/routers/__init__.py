"""Routers FastAPI — endpoints agrupados por domínio.

Cada router é um módulo com seus endpoints:
    - agent.py        → POST /api/chat
    - speech.py       → POST /api/stt, /api/tts
    - assessments.py  → GET /api/patients, /api/assessments
    - conversations.py → GET /api/conversations
    - health.py       → GET /health
"""
