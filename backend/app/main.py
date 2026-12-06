"""Partitura PWA — backend FastAPI."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from app.db import Base, engine, init_db
from app.routes import auth, songs, stems, scores, admin

Base.metadata.create_all(bind=engine)
init_db()

app = FastAPI(title="Partitura", description="Upload, separação em canais e partitura por canal.", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # v1 de teste; restrinja em produção
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(songs.router, prefix="/api/songs", tags=["songs"])
app.include_router(stems.router, prefix="/api/stems", tags=["stems"])
app.include_router(scores.router, prefix="/api/scores", tags=["scores"])
app.include_router(admin.router, prefix="/api/admin", tags=["admin"])

STORAGE = Path(__file__).resolve().parent.parent / "storage"
STORAGE.mkdir(exist_ok=True)
app.mount("/storage", StaticFiles(directory=str(STORAGE)), name="storage")


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "partitura", "version": "0.1.0"}
