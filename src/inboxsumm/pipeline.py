"""The whole path: email folder -> PDF text -> model -> checks -> database."""

from . import db
from .extract import BadAnswer, extract
from .mail import pdf_attachments
from .pdftext import extract_text
from .validate import check

EMPTY = {"stevilka": None, "datum": None, "dobavitelj": None, "postavke": []}


def run(con, folder, extract_fn=extract):
    """Process every new PDF and yield (source, status, reasons)."""
    for source, pdf in pdf_attachments(folder):
        if db.source_seen(con, source):
            yield source, "preskočeno", []
            continue
        note, reasons = EMPTY, []
        text = extract_text(pdf)
        if not text:
            reasons = ["PDF nima besedila (sken?)"]
        else:
            try:
                note = extract_fn(text)
                reasons = check(note, text)
            except BadAnswer as e:
                note, reasons = EMPTY, [f"neveljaven odgovor modela: {e}"]
            if note.get("stevilka") and db.note_exists(con, note.get("dobavitelj"), note["stevilka"]):
                reasons.append("dobavnica je že v bazi")
        yield source, db.save(con, note, source, reasons), reasons
