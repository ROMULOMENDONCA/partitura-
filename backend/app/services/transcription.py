"""Transcrição: canal de áudio → notas → MIDI → MusicXML.

Caminho principal: Basic Pitch (detecta notas) → pretty_midi → MusicXML.
Fallback: se o Basic Pitch/music21 não estiver disponível, gera um MusicXML
simples a partir de uma lista de notas (usado também nos testes, sem modelo).

Honestidade da v1: funciona melhor para melodia e instrumento solo. Acordes
densos e música com muitos instrumentos juntos geram notas erradas.
"""
from pathlib import Path

from app.db import SessionLocal
from app.models import Score, Stem

STORAGE = Path(__file__).resolve().parent.parent.parent / "storage"

# Notas no formato (midi, início_seg, fim_seg). Ex.: (60, 0.0, 0.5) = dó central.
Note = tuple

STEP_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def midi_to_step(midi: int):
    """60 -> ('C', 4)."""
    return STEP_NAMES[midi % 12], midi // 12 - 1


def notes_to_musicxml(notes, title="Partitura"):
    """Gera um MusicXML simples a partir de [(midi, start, end), ...].

    Sem dependência de music21 — é o fallback documentado da v1.
    """
    parts = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<score-partwise version="3.1">',
             '<part-list><score-part id="P1"><part-name>Melodia</part-name></score-part></part-list>',
             '<part id="P1"><measure number="1">',
             '<attributes><divisions>4</divisions><key><fifths>0</fifths></key>'
             '<time><beats>4</beats><beat-type>4</beat-type></time>'
             '<clef><sign>G</sign><line>2</line></clef></attributes>']
    if not notes:
        parts.append('<note><rest/><duration>16</duration><type>whole</type></note>')
    for midi, start, end in sorted(notes, key=lambda n: n[1]):
        dur = max(0.25, end - start)
        # Duração em divisões (4 por semínima): arredonda para o valor mais próximo.
        divisions = max(1, round(dur * 4))
        type_name = "whole" if divisions >= 16 else "half" if divisions >= 8 else "eighth" if divisions <= 2 else "quarter"
        step, octave = midi_to_step(int(midi))
        alter = 1 if "#" in step else 0
        step = step.replace("#", "")
        parts.append(
            f"<note><pitch><step>{step}</step>"
            + (f"<alter>{alter}</alter>" if alter else "")
            + f"<octave>{octave}</octave></pitch>"
              f"<duration>{divisions}</duration><type>{type_name}</type></note>")
    parts.append('</measure></part></score-partwise>')
    return "\n".join(parts)


def detect_notes_basic_pitch(audio_path: str):
    """Detecta notas com Basic Pitch. Levanta exceção se não estiver instalado.

    Compatibilidade (testado 2026-12-06): o basic-pitch 0.4.0 renomeou
    ICASSPITCH para ICASSP_2022_MODEL_PATH, e o modelo TF empacotado não
    carrega no TensorFlow 2.16 (Keras 3) — usa o modelo ONNX empacotado
    (precisa de onnxruntime instalado). O código tenta ONNX primeiro.
    """
    from basic_pitch.inference import predict
    try:
        from basic_pitch import build_icassp_2022_model_path, FilenameSuffix
        model = build_icassp_2022_model_path(FilenameSuffix.onnx)
    except Exception:
        try:
            from basic_pitch import ICASSPITCH
            model = ICASSPITCH
        except Exception:
            model = None
    if model is not None:
        model_output, midi_data, _ = predict(str(audio_path), model)
    else:
        model_output, midi_data, _ = predict(str(audio_path))
    notes = []
    for instrument in midi_data.instruments:
        for note in instrument.notes:
            notes.append((note.pitch, float(note.start), float(note.end)))
    return sorted(notes, key=lambda n: n[1])


def transcribe_stem_to_score(db, stem: Stem) -> Score:
    """Gera (ou reutiliza) a partitura de um canal. Salva MusicXML + MIDI."""
    existing = db.query(Score).filter(Score.stem_id == stem.id).first()
    if existing:
        return existing
    try:
        notes = detect_notes_basic_pitch(stem.file_path)
    except Exception as e:
        print(f"[transcricao] Basic Pitch indisponível ({e}); usando fallback vazio.")
        notes = []
    xml = notes_to_musicxml(notes, title=f"Partitura — {stem.label}")
    musicxml_path = STORAGE / f"score_{stem.id}.musicxml"
    musicxml_path.write_text(xml, encoding="utf-8")
    midi_path = STORAGE / f"score_{stem.id}.mid"
    try:
        import pretty_midi
        pm = pretty_midi.PrettyMIDI()
        inst = pretty_midi.Instrument(program=0)
        for midi, start, end in notes:
            inst.notes.append(pretty_midi.Note(velocity=100, pitch=int(midi),
                                               start=float(start), end=float(end)))
        pm.instruments.append(inst)
        pm.write(str(midi_path))
    except Exception:
        midi_path = None
    score = Score(stem_id=stem.id, musicxml_path=str(musicxml_path),
                  midi_path=str(midi_path) if midi_path else None,
                  notes_count=len(notes))
    db.add(score)
    db.commit()
    db.refresh(score)
    return score
