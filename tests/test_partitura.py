"""Testes da v1 — sem GPU, sem baixar modelo Demucs/Basic Pitch.
Rode: cd backend && python3 -m pytest ../tests/ -v
(precisa de fastapi/sqlalchemy instalados; os testes de serviço usam só funções puras)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))

import pytest
from app.auth import hash_password, verify_password
from app.models import STEM_KINDS, STEM_LABELS
from app.routes.songs import validate_upload
from app.services.transcription import midi_to_step, notes_to_musicxml


def test_auth_hash_e_verificacao():
    h = hash_password("senha-secreta-123")
    assert h != "senha-secreta-123"
    assert verify_password("senha-secreta-123", h) is True
    assert verify_password("senha-errada", h) is False


def test_upload_rejeita_nao_audio():
    with pytest.raises(ValueError):
        validate_upload("foto.png", 1024)
    with pytest.raises(ValueError):
        validate_upload("documento.pdf", 1024)


def test_upload_rejeita_maior_que_50mb():
    with pytest.raises(ValueError):
        validate_upload("musica.mp3", 51 * 1024 * 1024)


def test_upload_aceita_wav_mp3_no_limite():
    validate_upload("musica.wav", 1024)
    validate_upload("musica.mp3", 50 * 1024 * 1024)


def test_stem_metadata_quatro_canais():
    assert set(STEM_KINDS) == {"vocals", "drums", "bass", "other"}
    assert STEM_LABELS["vocals"] == "Vocal"
    assert STEM_LABELS["drums"] == "Bateria"
    assert STEM_LABELS["bass"] == "Baixo"
    assert STEM_LABELS["other"] == "Outros"


def test_midi_para_nota():
    assert midi_to_step(60) == ("C", 4)
    assert midi_to_step(69) == ("A", 4)
    assert midi_to_step(72) == ("C", 5)


def test_musicxml_de_lista_de_notas():
    xml = notes_to_musicxml([(60, 0.0, 0.5), (64, 0.5, 1.0), (67, 1.0, 1.5)])
    assert '<?xml version="1.0"' in xml
    assert "<step>C</step>" in xml
    assert "<step>E</step>" in xml
    assert "<step>G</step>" in xml
    assert "score-partwise" in xml


def test_musicxml_sem_notas_tem_pausa():
    xml = notes_to_musicxml([])
    assert "<rest/>" in xml
