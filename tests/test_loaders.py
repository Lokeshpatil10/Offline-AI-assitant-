from __future__ import annotations

import pytest

from app.ingestion.loaders import PDFLoadError, ExtractedPage, load_pdf_pages
from tests.helpers import make_sample_pdf


class TestLoadPDF:
    def test_extracts_text_per_page(self, tmp_path) -> None:
        pdf = make_sample_pdf(tmp_path / "doc.pdf", pages=["Hello first page.", "Second page here."])
        pages = load_pdf_pages(pdf)
        assert isinstance(pages, list)
        assert len(pages) == 2
        assert pages[0].page_number == 1
        assert pages[1].page_number == 2
        assert pages[0].text.strip()
        assert pages[1].text.strip()

    def test_returns_empty_string_for_page_without_text(self, tmp_path) -> None:
        pdf = make_sample_pdf(tmp_path / "blank.pdf", pages=[""])
        pages = load_pdf_pages(pdf)
        assert pages[0].text == ""


class TestCorruptPDF:
    def test_raises_for_corrupt_file(self, tmp_path) -> None:
        corrupt = tmp_path / "corrupt.pdf"
        corrupt.write_bytes(b"%PDF-1.4\nthis is clearly broken")
        with pytest.raises(PDFLoadError):
            load_pdf_pages(corrupt)


class TestPageNumbering:
    def test_page_numbers_start_at_one_and_increment(self, tmp_path) -> None:
        pdf = make_sample_pdf(tmp_path / "multi.pdf", page_count=3)
        pages = load_pdf_pages(pdf)
        assert [p.page_number for p in pages] == [1, 2, 3]


class TestDataclass:
    def test_extracted_page_is_frozen_dataclass(self) -> None:
        page = ExtractedPage(page_number=4, text="some text")
        assert page.page_number == 4
        assert page.text == "some text"
        with pytest.raises(Exception):
            page.page_number = 5  # immutable