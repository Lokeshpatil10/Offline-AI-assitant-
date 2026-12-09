#!/usr/bin/env python3
"""Rasterize the architecture SVG to a high-resolution PNG.

Uses the system Microsoft Edge via Playwright (no browser download needed),
the same path taken by scripts/capture_screenshots.py.

Output: docs/diagrams/architecture.png

Run:  python scripts/render_architecture_png.py
"""

from __future__ import annotations

from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SVG = ROOT / "docs" / "diagrams" / "architecture.svg"
PNG = ROOT / "docs" / "diagrams" / "architecture.png"

WIDTH, HEIGHT = 1340, 820
SCALE = 2  # output pixels = 2680 x 1640 for a sharp, zoomable image


def main() -> None:
    svg_uri = SVG.resolve().as_uri()
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge")
        page = browser.new_page(
            viewport={"width": WIDTH + 80, "height": HEIGHT + 80},
            device_scale_factor=SCALE,
        )
        page.goto(svg_uri)
        page.wait_for_timeout(600)
        page.screenshot(path=str(PNG), timeout=60000, clip=dict(x=0, y=0, width=WIDTH, height=HEIGHT))
        browser.close()
    print(f"Wrote {PNG} ({PNG.stat().st_size} bytes, {WIDTH * SCALE}x{HEIGHT * SCALE})")


if __name__ == "__main__":
    main()