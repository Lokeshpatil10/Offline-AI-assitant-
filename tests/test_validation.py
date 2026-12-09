from __future__ import annotations

from pathlib import Path

import pytest

from app.ingestion.exceptions import ValidationError
from app.ingestion.validation import validate_pdf_file


def _write(path: Path, data: bytes) -> Path:
    path.write_bytes(data)
    return path


class TestValidPDF:
    def test_passes_for_real_pdf(self, tmp_path) -> None:
        pdf = _write(tmp_path / "ok.pdf", b"%PDF-1.4\n...")
        validate_pdf_file(pdf)  # should not raise


class TestExtensionValidation:
    def test_rejects_non_pdf_extension(self, tmp_path) -> None:
        txt = _write(tmp_path / "notes.txt", b"just text")
        with pytest.raises(ValidationError, match="Only PDF"):
            validate_pdf_file(txt)

    def test_rejects_uppercase_mismatch_ok(self, tmp_path) -> None:
        pdf = _write(tmp_path / "Doc.PDF", b"%PDF-1.4")
        validate_pdf_file(pdf)  # extension check is case-insensitive

    def test_rejects_missing_extension(self, tmp_path) -> None:
        f = _write(tmp_path / "noext", b"%PDF-1.4")
        with pytest.raises(ValidationError, match="Only PDF"):
            validate_pdf_file(f)


class TestMissingFile:
    def test_raises_when_file_does_not_exist(self, tmp_path) -> None:
        with pytest.raises(ValidationError, match="does not exist"):
            validate_pdf_file(tmp_path / "nope.pdf")


class TestEmptyFile:
    def test_raises_for_empty_file(self, tmp_path) -> None:
        pdf = _write(tmp_path / "empty.pdf", b"")
        with pytest.raises(ValidationError, match="empty"):
            validate_pdf_file(pdf)


class TestSizeLimit:
    def test_raises_for_oversized_file(self, tmp_path) -> None:
        pdf = _write(tmp_path / "big.pdf", b"%PDF-" + b"0" * (2 * 1024 * 1024))
        with pytest.raises(ValidationError, match="too large"):
            validate_pdf_file(pdf, max_size_mb=1)


class TestHeaderValidation:
    def test_rejects_non_pdf_magic_bytes(self, tmp_path) -> None:
        pdf = _write(tmp_path / "fake.pdf", b"PK\x03\x04 not a pdf")
        with pytest.raises(ValidationError, match="valid PDF"):
            validate_pdf_file(pdf)