"""Extract the text layer of a PDF, keeping table columns apart."""

import io

from pypdf import PdfReader
from pypdf.errors import PyPdfError


def extract_text(pdf_bytes):
    """Return the text, or an empty string for a scan or an unreadable file."""
    try:
        pages = PdfReader(io.BytesIO(pdf_bytes)).pages
        return "\n".join(p.extract_text(extraction_mode="layout") or "" for p in pages).strip()
    except (PyPdfError, ValueError, KeyError):
        return ""
