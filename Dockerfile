# Python 3.11: o basic-pitch pede tensorflow<2.15.1, que não tem wheel para 3.12.
# (Com 3.12 o build do Docker falhou no Railway em 2026-12-06.)
FROM python:3.11-slim

WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg libsndfile1 \
    && rm -rf /var/lib/apt/lists/*
# Torch só de CPU (o da PyPI com CUDA é gigante e estoura o build).
ENV PIP_EXTRA_INDEX_URL=https://download.pytorch.org/whl/cpu
COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./backend/
COPY docker/entrypoint.sh ./entrypoint.sh
RUN chmod +x entrypoint.sh
ENV DATABASE_URL=sqlite:///./partitura.db
ENV SECRET_KEY=troque-esta-chave-em-producao
EXPOSE 8000
CMD ["./entrypoint.sh"]
