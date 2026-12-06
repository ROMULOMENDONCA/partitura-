"""Separação de instrumentos com Demucs (htdemucs, 4 canais).

Roda em segundo plano (BackgroundTasks). Na primeira execução o Demucs baixa
o modelo — é pesado e demora; no plano gratuito, separe músicas curtas (1–2 min).
Se o Demucs não estiver instalado, a função marca a música como failed com
mensagem clara, em vez de travar o servidor.
"""
import shutil
from pathlib import Path

from app.db import SessionLocal
from app.models import Song, Stem

STEM_FILES = {"vocals": "vocals.wav", "drums": "drums.wav", "bass": "bass.wav", "other": "other.wav"}
STORAGE = Path(__file__).resolve().parent.parent.parent / "storage"


def separate_song(song_id: int):
    """Job em segundo plano: separa a música e cria os 4 Stem no banco."""
    db = SessionLocal()
    try:
        song = db.query(Song).filter(Song.id == song_id).first()
        if not song:
            return
        song.status = "processing"
        db.commit()
        try:
            out_dir = _run_demucs(Path(song.file_path), song_id)
        except Exception as e:  # Demucs ausente, sem disco, áudio inválido...
            song.status = "failed"
            db.commit()
            print(f"[separacao] falhou song={song_id}: {e}")
            return
        for kind, filename in STEM_FILES.items():
            src = out_dir / filename
            if not src.exists():
                continue
            dest = STORAGE / f"song_{song_id}_{kind}.wav"
            shutil.copyfile(src, dest)
            db.add(Stem(song_id=song_id, kind=kind, file_path=str(dest)))
        song.status = "done"
        db.commit()
    finally:
        db.close()


def _run_demucs(input_path: Path, song_id: int) -> Path:
    """Chama o Demucs via API Python. Levanta exceção se não estiver instalado."""
    from demucs import api as demucs_api  # import tardio: testes não precisam dele
    separator = demucs_api.Separator(model="htdemucs")
    out_dir = STORAGE / f"song_{song_id}_stems"
    out_dir.mkdir(parents=True, exist_ok=True)
    # Demucs grava em out_dir/<modelo>/<nome>/vocals.wav etc.
    _, out = separator.separate_audio_file(str(input_path))
    for kind in STEM_FILES:
        wav = out[kind]
        dest = out_dir / STEM_FILES[kind]
        # torchaudio >= 2.11 exige o pacote torchcodec para salvar WAV;
        # se ele faltar, salva com soundfile (fallback testado em 2026-12-06).
        try:
            import torchaudio
            torchaudio.save(str(dest), wav.cpu(), 44100)
        except Exception:
            import soundfile as sf
            arr = wav.cpu().numpy()
            # soundfile espera (amostras, canais): tensor é (canais, amostras)
            sf.write(str(dest), arr.T, 44100)
    return out_dir
