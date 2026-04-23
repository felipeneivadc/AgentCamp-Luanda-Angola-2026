"""Router de healthcheck.

Endpoint simples que retorna {"status": "ok"} para verificar se a API
está no ar. Usado por load balancers, Docker health checks e monitoramento.

Exemplo de uso:
    curl http://localhost:8000/health
    → {"status": "ok"}
"""

from fastapi import APIRouter

# tags=["health"] agrupa este endpoint no Swagger UI sob a seção "health"
router = APIRouter(tags=["health"])


@router.get("/health")
async def healthcheck():
    """Retorna status da API. Sempre responde 200 se o servidor está rodando."""
    return {"status": "ok"}
