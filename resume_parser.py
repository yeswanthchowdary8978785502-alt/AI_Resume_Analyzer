"""Extract readable text from PDF and DOCX files without saving them."""

from io import BytesIO
from pathlib import Path

import pymupdf
from docx import Document


MAX_UPLOAD_BYTES = 10 * 1024 * 1024


def extract_resume_text(file_name: str, file_bytes: bytes) -> str:
    """Return text from a PDF or DOCX byte string, keeping the file in memory."""
    suffix = Path(file_name).suffix.lower()
    if suffix not in {".pdf", ".docx"}:
        raise ValueError("Please upload a PDF or DOCX file.")
    if len(file_bytes) > MAX_UPLOAD_BYTES:
        raise ValueError("This file is larger than 10 MB. Please choose a smaller file.")
    if not file_bytes:
        raise ValueError("The uploaded file is empty.")

    try:
        if suffix == ".pdf":
            return _extract_pdf(file_bytes)
        return _extract_docx(file_bytes)
    except ValueError:
        raise
    except Exception as error:
        raise ValueError(
            f"Could not read this {suffix[1:].upper()} file. It may be damaged or use an unsupported format."
        ) from error


def _extract_pdf(file_bytes: bytes) -> str:
    """Extract selectable text from each page of a PDF."""
    with pymupdf.open(stream=file_bytes, filetype="pdf") as pdf:
        if pdf.needs_pass:
            raise ValueError("This PDF is password-protected. Please choose an unlocked file.")
        return "\n\n".join(page.get_text("text") for page in pdf)


def _extract_docx(file_bytes: bytes) -> str:
    """Extract paragraph and table text from a DOCX document."""
    document = Document(BytesIO(file_bytes))
    parts = [paragraph.text for paragraph in document.paragraphs if paragraph.text.strip()]

    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.replace("\n", " ").strip() for cell in row.cells]
            if any(cells):
                parts.append(" | ".join(cells))

    return "\n".join(parts)
