import pytest

from app.core.exceptions import AppError
from app.utils.validators import validate_pdf


def test_upload_validation_rejects_non_pdf():
    with pytest.raises(AppError, match="Only PDF"):
        validate_pdf("report.docx", 10, 100)


def test_upload_validation_rejects_oversized_file():
    with pytest.raises(AppError, match="upload limit"):
        validate_pdf("report.pdf", 101, 100)
