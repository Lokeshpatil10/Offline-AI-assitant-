#!/usr/bin/env python3
"""Capture real UI screenshots by driving the running app with Playwright.

Uses the system Microsoft Edge (no browser download) in headless mode. Runs a
private Streamlit instance against the isolated ``data/demo_shots/`` workspace
so real data is never touched, then walks the UI and saves PNGs into
``docs/screenshots/``.

    python scripts/capture_screenshots.py

Requires: playwright, Microsoft Edge, and a running Ollama (for the Ask page).
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = _SCRIPT_DIR.parent
sys.path.insert(0, str(PROJECT_ROOT))

from tests.helpers import make_sample_pdf  # noqa: E402

SHOTS_DIR = PROJECT_ROOT / "docs" / "screenshots"
DEMO_DIR = PROJECT_ROOT / "data" / "demo_shots"
PORT = 8511
BASE_URL = f"http://localhost:{PORT}"
ADMIN_USER = "admin"
ADMIN_PASS = "admin-demo-pass"


def _seed_pdf() -> Path:
    pdf = DEMO_DIR / "hr_policy.pdf"
    make_sample_pdf(
        pdf,
        pages=[
            "Employees may work remotely two days each week.",
            "Annual leave is credited at the start of every year.",
            "Expenses must be reimbursed within 30 days.",
        ],
    )
    return pdf


def _app_env() -> dict[str, str]:
    env = dict(os.environ)
    env.update(
        {
            "DATA_DIR": str(DEMO_DIR),
            "DOCUMENTS_DIR": str(DEMO_DIR / "documents"),
            "CHROMA_DIR": str(DEMO_DIR / "chroma"),
            "DB_PATH": str(DEMO_DIR / "app.db"),
            "AUTH_DB_PATH": str(DEMO_DIR / "auth.db"),
            "LOG_DIR": str(DEMO_DIR / "logs"),
            "ADMIN_USERNAME": ADMIN_USER,
            "ADMIN_PASSWORD": ADMIN_PASS,
        }
    )
    return env


def _start_app() -> subprocess.Popen:
    proc = subprocess.Popen(
        [
            sys.executable, "-m", "streamlit", "run", "app/main.py",
            "--server.headless=true",
            f"--server.port={PORT}",
            "--browser.gatherUsageStats=false",
        ],
        cwd=str(PROJECT_ROOT),
        env=_app_env(),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    _wait_for_server()
    return proc


def _wait_for_server(timeout: float = 120.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"{BASE_URL}/_stcore/health", timeout=3):
                return
        except (urllib.error.URLError, ConnectionError, OSError):
            time.sleep(1.0)
    raise RuntimeError("Streamlit did not become ready in time.")


def main() -> None:
    SHOTS_DIR.mkdir(parents=True, exist_ok=True)
    DEMO_DIR.mkdir(parents=True, exist_ok=True)
    pdf_path = _seed_pdf()

    proc = _start_app()
    from playwright.sync_api import sync_playwright

    saved: list[str] = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="msedge", headless=True)
            page = browser.new_page(viewport={"width": 1440, "height": 950})
            page.set_default_timeout(120_000)

            def shot(name: str) -> None:
                path = SHOTS_DIR / name
                page.screenshot(path=str(path), full_page=False)
                saved.append(name)
                print(f"  saved {name}")

            page.goto(BASE_URL, wait_until="load")
            page.wait_for_selector("input[type='password']", timeout=120_000)
            page.wait_for_timeout(1500)
            shot("01-login.png")

            # Sign in.
            page.locator("input[type='text']").first.fill(ADMIN_USER)
            page.locator("input[type='password']").first.fill(ADMIN_PASS)
            page.get_by_role("button", name="Sign in").click()
            page.get_by_text("Signed in as").wait_for(timeout=120_000)
            page.wait_for_timeout(2500)
            shot("02-dashboard.png")

            sidebar = page.locator("section[data-testid='stSidebar']")

            # Documents: upload + index.
            sidebar.get_by_text("Documents", exact=True).click()
            page.locator("input[type='file']").wait_for(state="attached", timeout=60_000)
            page.wait_for_timeout(1500)
            page.locator("input[type='file']").set_input_files(str(pdf_path))
            page.wait_for_timeout(2500)
            page.get_by_role("button", name="Index uploaded files").click()
            page.get_by_text("hr_policy.pdf").first.wait_for(timeout=120_000)
            page.wait_for_timeout(2000)
            shot("03-documents.png")

            # Ask: grounded answer + sources + inspection.
            sidebar.get_by_text("Ask", exact=True).click()
            page.get_by_placeholder(
                "e.g. How many remote work days are allowed?"
            ).wait_for(timeout=60_000)
            page.wait_for_timeout(1500)
            page.get_by_placeholder(
                "e.g. How many remote work days are allowed?"
            ).fill("How many remote work days are allowed?")
            page.get_by_role("button", name="Ask", exact=True).click()
            page.get_by_text("Retrieval inspection", exact=False).first.wait_for(
                timeout=180_000
            )
            page.wait_for_timeout(1500)
            shot("04-ask-answer.png")

            source_header = page.get_by_text("Sources (", exact=False).first
            source_header.click()
            page.wait_for_timeout(1200)
            shot("05-sources.png")

            inspection = page.get_by_text("Retrieval inspection", exact=False).first
            inspection.click()
            page.wait_for_timeout(1200)
            shot("06-retrieval-inspection.png")

            # Not-found behaviour.
            box = page.get_by_placeholder(
                "e.g. How many remote work days are allowed?"
            )
            box.fill("What is the office Wi-Fi password?")
            page.get_by_role("button", name="Ask", exact=True).click()
            page.get_by_text("couldn't find", exact=False).first.wait_for(timeout=180_000)
            page.wait_for_timeout(1500)
            shot("07-not-found.png")

            # Admin tabs.
            sidebar.get_by_text("Admin", exact=True).click()
            page.get_by_role("tab", name="Users").wait_for(timeout=60_000)
            page.wait_for_timeout(1500)
            shot("08-admin-users.png")

            page.get_by_role("tab", name="Workspaces").click()
            page.wait_for_timeout(1500)
            shot("09-admin-workspaces.png")

            page.get_by_role("tab", name="Audit log").click()
            page.wait_for_timeout(1500)
            shot("10-audit-log.png")

            browser.close()
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            proc.kill()

    print(f"\nCaptured {len(saved)} screenshot(s) in {SHOTS_DIR}")


if __name__ == "__main__":
    main()
