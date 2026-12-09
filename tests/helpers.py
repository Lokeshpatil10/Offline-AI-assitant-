from __future__ import annotations

from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def make_sample_pdf(
    path: Path,
    pages: list[str] | None = None,
    page_count: int = 1,
) -> Path:
    """Build a real text-based PDF for tests and demos.

    Requires reportlab (a dev/test dependency, not a runtime one).
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    pages = pages or [f"Sample page {i + 1} content." for i in range(page_count)]

    c = canvas.Canvas(str(path), pagesize=A4)
    width, height = A4
    for page in pages:
        c.drawString(72, height - 72, page)
        c.showPage()
    c.save()
    return path