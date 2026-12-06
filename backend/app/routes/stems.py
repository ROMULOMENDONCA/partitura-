"""Rotas de canais (stems): baixar o áudio e gerar a partitura do canal."""
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.db import SessionLocal, get_db
from app.models import Score, Stem, User
from app.services.transcription import transcribe_stem_to_score

router = APIRouter()


def _stem_of_user(stem_id: int, user: User, db: Session):
    stem = db.query(Stem).join(Stem.song).filter(
        Stem.id == stem_id, Stem.song.has(owner_id=user.id)).first()
    if not stem:
        raise HTTPException(404, "Canal não encontrado.")
    return stem


@router.get("/{stem_id}/audio")
def stem_audio(stem_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    stem = _stem_of_user(stem_id, user, db)
    if not stem.file_path or not Path(stem.file_path).exists():
        raise HTTPException(404, "Áudio do canal ainda não pronto.")
    return FileResponse(stem.file_path, media_type="audio/wav", filename=f"{stem.kind}.wav")


@router.post("/{stem_id}/score", status_code=201)
def generate_score(stem_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    stem = _stem_of_user(stem_id, user, db)
    existing = db.query(Score).filter(Score.stem_id == stem.id).first()
    if existing:
        return {"id": existing.id, "stem_id": stem.id, "notes_count": existing.notes_count}
    score = transcribe_stem_to_score(db, stem)
    return {"id": score.id, "stem_id": stem.id, "notes_count": score.notes_count}
