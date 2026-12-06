#!/bin/sh
# Entrypoint do backend: sobe o FastAPI. O Demucs baixa o modelo só na 1ª separação.
# Respeita $PORT (Render/HF definem a porta) e usa 8000 como padrão local.
set -e
cd /app/backend
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
