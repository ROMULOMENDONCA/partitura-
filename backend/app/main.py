"""Partitura PWA — backend FastAPI."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from app.db import Base, engine, init_db
from app.routes import auth, songs, stems, scores, admin

Base.metadata.create_all(bind=engine)
init_db()

app = FastAPI(title="Partitura", description="Upload, separação em canais e partitura por canal.", version="0.2.0")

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
    return {"status": "ok", "service": "partitura", "version": "0.2.0"}


@app.on_event("startup")
def recover_stuck_jobs():
    """Se o processo morreu no meio de uma separação, o status fica preso
    em 'processing' e nada retoma o trabalho. Na subida, reenfileira
    essas músicas para separar de novo (visto no Railway em 2026-12-06:
    o processo reiniciou 77 s após um upload e a song=5 ficou presa)."""
    import threading
    from app.db import SessionLocal
    from app.models import Song
    from app.services.separation import separate_song
    db = SessionLocal()
    try:
        stuck = db.query(Song).filter(Song.status == "processing").all()
        ids = []
        for song in stuck:
            # Se o arquivo sumiu num redeploy (disco temporário), não adianta
            # retomar: marca como falha para o usuário enviar de novo.
            if song.file_path and Path(song.file_path).exists():
                song.status = "pending"
                ids.append(song.id)
                print(f"[startup] retomando separacao song={song.id}", flush=True)
            else:
                song.status = "failed"
                print(f"[startup] arquivo perdido, song={song.id} marcada como failed",
                      flush=True)
        db.commit()
    finally:
        db.close()
    for sid in ids:
        threading.Thread(target=separate_song, args=(sid,), daemon=True).start()
