"""Rotas de administração: listar usuários/músicas e apagar música."""
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import require_admin
from app.db import get_db
from app.models import Song, User

router = APIRouter()


@router.get("/users")
def list_users(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    return [{"id": u.id, "email": u.email, "is_admin": u.is_admin}
            for u in db.query(User).order_by(User.id).all()]


@router.get("/songs")
def list_all_songs(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    return [{"id": s.id, "title": s.title, "status": s.status, "owner_id": s.owner_id}
            for s in db.query(Song).order_by(Song.id.desc()).all()]


@router.delete("/songs/{song_id}")
def delete_song(song_id: int, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    song = db.query(Song).filter(Song.id == song_id).first()
    if not song:
        raise HTTPException(404, "Música não encontrada.")
    for stem in song.stems:
        if stem.file_path and Path(stem.file_path).exists():
            Path(stem.file_path).unlink(missing_ok=True)
    if song.file_path and Path(song.file_path).exists():
        Path(song.file_path).unlink(missing_ok=True)
    db.delete(song)
    db.commit()
    return {"deleted": song_id}
