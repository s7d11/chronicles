FROM python:3.11-slim-bookworm

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    BULON_DATA_DIR=/data \
    BULON_AUTO_RESUME=1 \
    HF_XET_CHUNK_CACHE_SIZE_BYTES=0 \
    HF_HUB_DISABLE_PROGRESS_BARS=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
    "setuptools>=65,<81" \
    "fastapi>=0.115" \
    "uvicorn[standard]>=0.30" \
    "httpx>=0.27" \
    "numpy>=1.23,<2.0" \
    "scipy>=1.13" \
    "pydantic>=2.7" \
    "huggingface-hub>=0.24" \
    "git+https://github.com/mlsftwrs/sebeni.git" \
    && pip install --no-cache-dir --no-deps "git+https://github.com/maslinych/daba.git"

COPY bench/ ./bench/
COPY bulon_lab/ ./bulon_lab/
COPY site/data/leaderboard.json ./site/data/leaderboard.json
COPY site/data/edition5.json ./site/data/edition5.json
COPY site/data/vol1_ed6.json ./site/data/vol1_ed6.json

EXPOSE 8080

CMD ["sh", "-c", "uvicorn bulon_lab.server:create_app --factory --host 0.0.0.0 --port ${PORT:-8080}"]
