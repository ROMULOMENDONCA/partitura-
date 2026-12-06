"""Rotas de músicas: upload, lista, detalhe. A separação roda em segundo plano."""
import os
import shutil
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.db import SessionLocal, get_db
from app.models import Song, User
from app.services.separation import separate_song

router = APIRouter()

MAX_BYTES = 50 * 1024 * 1024  # 50 MB na v1
ALLOWED_EXT = {".wav", ".mp3"}
UPLOADS = Path(__file__).resolve().parent.parent.parent / "uploads"
UPLOADS.mkdir(exist_ok=True)


def validate_upload(filename: str, size: int):
    """Validação usada também nos testes (sem precisar de arquivo real)."""
    ext = Path(filename or "").suffix.lower()
    if ext not in ALLOWED_EXT:
        raise ValueError("Envie um arquivo WAV ou MP3.")
    if size > MAX_BYTES:
        raise ValueError("Arquivo maior que 50 MB (limite da v1).")


@router.post("/upload", status_code=201)
async def upload_song(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: str = Form(""),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    data = await file.read()
    try:
        validate_upload(file.filename, len(data))
    except ValueError as e:
        raise HTTPException(400, str(e))
    song = Song(title=title or file.filename, original_filename=file.filename,
                status="pending", owner_id=user.id)
    db.add(song)
    db.commit()
    db.refresh(song)
    ext = Path(file.filename).suffix.lower()
    dest = UPLOADS / f"song_{song.id}{ext}"
    dest.write_bytes(data)
    song.file_path = str(dest)
    db.commit()
    # Separação em segundo plano — não trava o upload.
    background_tasks.add_task(separate_song, song.id)
    return {"id": song.id, "title": song.title, "status": song.status}


@router.get("/")
def list_songs(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    songs = db.query(Song).filter(Song.owner_id == user.id).order_by(Song.id.desc()).all()
    return [{"id": s.id, "title": s.title, "original_filename": s.original_filename,
             "status": s.status} for s in songs]


@router.get("/{song_id}")
def get_song(song_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    song = db.query(Song).filter(Song.id == song_id, Song.owner_id == user.id).first()
    if not song:
        raise HTTPException(404, "Música não encontrada.")
    return {
        "id": song.id, "title": song.title, "original_filename": song.original_filename,
        "status": song.status,
        "stems": [{"id": st.id, "kind": st.kind, "label": st.label} for st in song.stems],
    }
