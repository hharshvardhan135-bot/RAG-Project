from pathlib import Path

from app.core.exceptions import AppError


def validate_pdf(filename: str, size: int, max_size: int) -> None:
    if Path(filename).suffix.lower() != ".pdf":
        raise AppError("Only PDF files are supported.")
    if size <= 0:
        raise AppError("The uploaded file is empty.")
    if size > max_size:
        raise AppError(f"File exceeds the {max_size // (1024 * 1024)} MB upload limit.", 413)
