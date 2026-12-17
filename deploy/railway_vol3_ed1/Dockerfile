FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    VERITAS_DATA_DIR=/data \
    PORT=8000

WORKDIR /app

RUN pip install --no-cache-dir \
    fastapi==0.115.12 \
    uvicorn[standard]==0.34.0 \
    httpx==0.28.1 \
    numpy==2.2.4 \
    pydantic==2.11.3 \
    huggingface-hub==0.30.2

COPY veritas_lab /app/veritas_lab
COPY proofs/veritas_council_proofs/lean-toolchain /app/proofs/veritas_council_proofs/lean-toolchain
COPY proofs/veritas_council_proofs/VeritasProofs/Invariants.lean /app/proofs/veritas_council_proofs/VeritasProofs/Invariants.lean

RUN mkdir -p /data

EXPOSE 8000

CMD ["sh", "-c", "uvicorn veritas_lab.server:app --host 0.0.0.0 --port ${PORT:-8000}"]
