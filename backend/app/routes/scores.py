"""Rotas de partitura: baixar MusicXML e PDF."""
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, Response
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.db import get_db
from app.models import Score, User
from app.services.sheet import score_to_pdf_bytes

router = APIRouter()


def _score_of_user(score_id: int, user: User, db: Session):
    score = db.query(Score).filter(Score.id == score_id).first()
    if not score or score.stem.song.owner_id != user.id:
        raise HTTPException(404, "Partitura não encontrada.")
    return score


@router.get("/{score_id}/musicxml")
def download_musicxml(score_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    score = _score_of_user(score_id, user, db)
    if not score.musicxml_path or not Path(score.musicxml_path).exists():
        raise HTTPException(404, "MusicXML ainda não gerado.")
    return FileResponse(score.musicxml_path, media_type="application/vnd.recordare.musicxml+xml",
                        filename="partitura.musicxml")


@router.get("/{score_id}/pdf")
def download_pdf(score_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    score = _score_of_user(score_id, user, db)
    pdf = score_to_pdf_bytes(score.musicxml_path)
    return Response(content=pdf, media_type="application/pdf", headers={
        "Content-Disposition": "attachment; filename=partitura.pdf"})
