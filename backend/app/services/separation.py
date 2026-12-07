"""Separação de instrumentos com Demucs (mdx_extra_q, 4 canais).

Roda em segundo plano (BackgroundTasks). Na primeira execução o Demucs baixa
o modelo — é pesado e demora; no plano gratuito, separe músicas curtas (1–2 min).
Se o Demucs não estiver instalado, a função marca a música como failed com
mensagem clara, em vez de travar o servidor.

Modelo: `mdx_extra_q` (quantizado, ~20 MB) em vez de `htdemucs` (80 MB).
O `htdemucs` era morto pelo sistema com exit -9 (falta de memória) no
container gratuito de 512 MB do SnapDeploy — até música de 1 minuto falhava
(2026-12-07, songs 7 e 8). O modelo quantizado usa bem menos memória e
gera os mesmos 4 canais (vocals, drums, bass, other).
"""
import shutil
from pathlib import Path

from app.db import SessionLocal
from app.models import Song, Stem

MODEL = "mdx_extra_q"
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
        print(f"[separacao] iniciando song={song_id}", flush=True)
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
        print(f"[separacao] concluida song={song_id}", flush=True)
    finally:
        db.close()


def _run_demucs(input_path: Path, song_id: int) -> Path:
    """Chama o Demucs via CLI (python -m demucs). Levanta exceção se falhar.

    O Demucs 4.0.1 NÃO tem módulo Python `demucs.api` — a API usada antes
    não existe nessa versão, e foi isso que quebrou a separação no Railway
    ("cannot import name 'api' from 'demucs'"). A CLI é o caminho testado
    no teste real de 2026-12-06 (Netinho e Sonho de Palhaço, 4 stems).
    Saída da CLI: <out_dir>/mdx_extra_q/<nome-da-faixa>/vocals.wav etc.
    """
    import os
    import subprocess
    import sys

    # O disco do servidor é temporário: num redeploy o arquivo enviado some.
    # O Demucs, com o arquivo ausente, só pula a faixa e sai com código 0,
    # sem gerar nada — por isso o erro antes era confuso ("não gerou vocals").
    if not input_path.exists():
        raise RuntimeError(
            f"arquivo de origem não existe: {input_path} "
            f"(o disco do servidor é temporário e o arquivo se perdeu num redeploy; "
            f"envie a música novamente)")
    out_dir = STORAGE / f"song_{song_id}_stems"
    out_dir.mkdir(parents=True, exist_ok=True)
    # Limita as threads do torch: sem isso o Demucs ocupa toda a CPU do
    # container, o healthcheck do Railway não responde e o processo é
    # reiniciado no meio da separação (visto em 2026-12-06). 1 thread
    # também reduz a memória usada — importante no container de 512 MB.
    env = dict(os.environ)
    env["OMP_NUM_THREADS"] = "1"
    env["MKL_NUM_THREADS"] = "1"
    env["TORCH_NUM_THREADS"] = "1"
    result = subprocess.run(
        [sys.executable, "-m", "demucs", "-n", MODEL, "-d", "cpu",
         "--out", str(out_dir), str(input_path)],
        capture_output=True, text=True, timeout=3600, env=env,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"demucs CLI falhou (exit {result.returncode}): "
            f"{(result.stderr or result.stdout or '')[-2000:]}")
    track_dir = out_dir / MODEL / input_path.stem
    for kind in STEM_FILES:
        src = track_dir / STEM_FILES[kind]
        if not src.exists():
            raise RuntimeError(f"demucs não gerou {kind}: esperado {src}")
        shutil.copyfile(src, out_dir / STEM_FILES[kind])
    return out_dir
