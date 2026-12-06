FROM python:3.12-slim

WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg libsndfile1 \
    && rm -rf /var/lib/apt/lists/*
COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./backend/
COPY docker/entrypoint.sh ./entrypoint.sh
RUN chmod +x entrypoint.sh
ENV DATABASE_URL=sqlite:///./partitura.db
ENV SECRET_KEY=troque-esta-chave-em-producao
EXPOSE 8000
CMD ["./entrypoint.sh"]
