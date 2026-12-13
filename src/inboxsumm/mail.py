"""Read emails from a folder of .eml files and take out their PDF attachments."""

from email import policy
from email.parser import BytesParser
from pathlib import Path


def pdf_attachments(folder):
    """Yield (source, pdf_bytes) for every PDF attachment, in file-name order."""
    for path in sorted(Path(folder).glob("*.eml")):
        with path.open("rb") as f:
            msg = BytesParser(policy=policy.default).parse(f)
        for part in msg.iter_attachments():
            name = part.get_filename() or "brez-imena.pdf"
            if part.get_content_type() == "application/pdf" or name.lower().endswith(".pdf"):
                yield f"{path.name}/{name}", part.get_payload(decode=True) or b""
