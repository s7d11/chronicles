FROM python:3.11-slim-bookworm

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    SWARM_SEBENI_DATA_DIR=/data \
    HF_XET_CHUNK_CACHE_SIZE_BYTES=0 \
    HF_HUB_DISABLE_PROGRESS_BARS=1

WORKDIR /app

RUN pip install --no-cache-dir \
    fastapi>=0.115 \
    "uvicorn[standard]>=0.30" \
    httpx>=0.27 \
    numpy>=1.26 \
    scipy>=1.13 \
    pydantic>=2.7 \
    huggingface-hub>=0.24

COPY swarm_sebeni/ ./swarm_sebeni/
COPY site/data/sebeni_grammar_*.json ./site/data/

EXPOSE 8080

CMD ["sh", "-c", "uvicorn swarm_sebeni.server:app --host 0.0.0.0 --port ${PORT:-8080} --ws-ping-interval 15 --ws-ping-timeout 30"]
