# ============================================================================
# Dockerfile — Live Agent Health API
# ============================================================================
# Constrói uma imagem Docker para rodar a API FastAPI em container.
#
# Para buildar:
#   docker build -t live-agent-health .
#
# Para rodar:
#   docker run -p 8000:8000 --env-file .env live-agent-health
#
# Ou use docker-compose (recomendado):
#   docker-compose up --build
# ============================================================================

# Imagem base: Python 3.11 slim (menor e mais rápida que a full)
FROM python:3.11-slim

# Define o diretório de trabalho dentro do container
WORKDIR /app

# Copia apenas o pyproject.toml primeiro (camada de cache do Docker)
# Se as dependências não mudaram, o Docker reutiliza o cache desta camada
COPY pyproject.toml .
RUN pip install --no-cache-dir .

# Copia o código-fonte e dados
# (feito DEPOIS do pip install para aproveitar o cache de dependências)
COPY src/ src/
COPY data/ data/

# Porta que a API escuta (documentação, não abre a porta de fato)
EXPOSE 8000

# Comando para iniciar a API
# --host 0.0.0.0 permite acesso de fora do container
CMD ["uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
