"""Partitura: servir MusicXML e exportar PDF.

PDF na v1: um PDF simples e legível com o título e a lista de notas
(uma linha por nota: nome + oitava + início/fim). Não é uma pauta desenhada
profissional — a pauta desenhada aparece na tela via VexFlow, e o MusicXML
abre em MuseScore/Finale para impressão profissional. Gerar pauta em PDF
sem dependência pesada (LilyPond/MuseScore) é trabalho da v2.
"""
from pathlib import Path


def _escape_pdf_text(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def score_to_pdf_bytes(musicxml_path: str) -> bytes:
    """Gera um PDF mínimo (uma página, texto) a partir do MusicXML."""
    notes = []
    try:
        import xml.etree.ElementTree as ET
        root = ET.parse(musicxml_path).getroot()
        for note in root.iter("note"):
            pitch = note.find("pitch")
            if pitch is None:
                continue
            step = pitch.findtext("step", "")
            octave = pitch.findtext("octave", "")
            notes.append(f"{step}{octave}")
    except Exception:
        notes = []
    lines = ["Partitura - Partitura PWA", "", f"Notas detectadas: {len(notes)}", ""]
    lines += notes[:200] if notes else ["Nenhuma nota detectada neste canal."]
    lines.append("")
    lines.append("Abra o MusicXML no MuseScore para a pauta completa e impressao profissional.")
    content = "BT /F1 14 Tf 40 780 Td 16 TL "
    for line in lines:
        content += f"({_escape_pdf_text(line)}) Tj T* "
    content += "ET"
    stream = content.encode("latin-1", errors="replace")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    for off in offsets:
        out += f"{off:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode()
    return bytes(out)
