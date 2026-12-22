# Render deployment of Airmox Studio.
# Identical app to the source tree; this file only adds CPU-only PyTorch,
# a writable data directory and a start command that honours Render's $PORT.
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    AIRM0X_DATABASE=/opt/airmox/data/airmox.db \
    AIRM0X_DATA_DIR=/opt/airmox/data \
    AIRM0X_CHECKPOINT_DIR=/opt/airmox/checkpoints \
    AIRM0X_UPLOAD_DIR=/opt/airmox/uploads \
    AIRM0X_ALLOW_REGISTRATION=1

WORKDIR /opt/airmox

RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

# CPU-only PyTorch: the default PyPI wheel pulls the whole CUDA stack.
RUN python -m pip install --upgrade pip \
    && pip install --index-url https://download.pytorch.org/whl/cpu torch

COPY requirements.txt ./requirements.txt
RUN pip install -r requirements.txt

COPY . .
RUN mkdir -p data checkpoints uploads

EXPOSE 10000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-10000}"]
