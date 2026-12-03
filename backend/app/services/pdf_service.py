from pathlib import Path

import pymupdf as fitz

from app.core.exceptions import AppError
from app.utils.text_cleaner import clean_text


def extract_pages(file_path: Path) -> list[dict[str, int | str]]:
    try:
        with fitz.open(file_path) as pdf:
            if pdf.is_encrypted:
                raise AppError("Password-protected PDFs are not supported.")
            pages = [{"page_number": i + 1, "text": clean_text(page.get_text("text"))} for i, page in enumerate(pdf)]
    except AppError:
        raise
    except Exception as exc:
        raise AppError("The uploaded PDF is invalid or corrupted.") from exc
    if not any(page["text"] for page in pages):
        raise AppError("No extractable text was found in this PDF.")
    return pages


def extract_metadata(file_path: Path) -> dict[str, str]:
    try:
        with fitz.open(file_path) as pdf:
            return {key: value for key, value in pdf.metadata.items() if value}
    except Exception:
        return {}
