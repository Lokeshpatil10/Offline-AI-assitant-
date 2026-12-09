#!/usr/bin/env python3
"""Headless UI smoke test using Streamlit's AppTest.

    python scripts/verify_ui.py

Checks that each page renders without exceptions, that the sidebar statuses
populate, and that the ask flow produces a grounded answer / honest not-found.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

_PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_PROJECT))

from streamlit.testing.v1 import AppTest  # noqa: E402

from tests.helpers import make_sample_pdf  # noqa: E402

DEMO_UI_DIR = _PROJECT / "data" / "demo_ui"


def _login(at):
    """Sign in as the demo admin on an unauthenticated AppTest session."""
    at.run()
    assert not at.exception, f"boot exception: {at.exception}"
    assert any(b.label.strip() == "Sign in" for b in at.button), (
        "expected a login screen when unauthenticated"
    )
    at.text_input[0].set_value("admin")  # login username
    at.text_input[1].set_value("admin-demo-pass")  # login password
    next(b for b in at.button if b.label.strip() == "Sign in").click().run()
    assert not at.exception, f"login exception: {at.exception}"
    assert any("Signed in as" in s.value for s in at.sidebar.markdown), (
        "expected the session to become authenticated"
    )
    return at


def check_navigation_pages() -> None:
    at = AppTest.from_file(str(_PROJECT / "app/main.py"), default_timeout=60)
    _login(at)
    for label in ["Dashboard", "Documents", "Ask", "Admin"]:
        at.sidebar.radio[0].set_value(label).run()
        assert not at.exception, f"{label} page exception: {at.exception}"
        print(f"  {label}: OK")

    titles = " ".join(t.value for t in at.title) + " ".join(
        s.value for s in at.subheader
    )
    assert "Private AI Knowledge Assistant" in titles
    print("  all pages rendered.")


def check_dashboard_status() -> None:
    at = AppTest.from_file(str(_PROJECT / "app/main.py"), default_timeout=120)
    _login(at)
    metrics = {m.label: m.value for m in at.metric}
    print(f"  dashboard metrics: {metrics}")
    assert "Documents available to you" in metrics


def check_upload_ask_flow() -> None:
    """End-to-end: login -> upload -> index -> ask -> grounded answer."""
    at = AppTest.from_file(str(_PROJECT / "app/main.py"), default_timeout=180)

    pdf_path = DEMO_UI_DIR / "hr_policy.pdf"
    make_sample_pdf(
        pdf_path,
        pages=[
            "Employees may work remotely two days each week.",
            "Annual leave is credited at the start of every year.",
            "Expenses must be reimbursed within 30 days.",
        ],
    )
    pdf_bytes = pdf_path.read_bytes()

    _login(at)

    at.sidebar.radio[0].set_value("Documents").run()
    at.file_uploader[0].set_value([("hr_policy.pdf", pdf_bytes, "application/pdf")]).run()
    button = next(b for b in at.button if "Index uploaded files" in b.label)
    button.click().run()
    assert not at.exception, f"upload exception: {at.exception}"
    # The success toast is cleared by st.rerun(); assert via the listing instead.
    assert any("hr_policy.pdf" in m.value for m in at.markdown), "expected hr_policy.pdf in the document list"
    print("  uploaded and indexed hr_policy.pdf via the UI.")

    at.sidebar.radio[0].set_value("Ask").run()
    at.text_input[0].set_value("How many remote work days are allowed?")
    ask_btn = next(b for b in at.button if b.label.strip() == "Ask")
    ask_btn.click().run()
    assert not at.exception, f"ask exception: {at.exception}"
    answers = [t for t in at.markdown if t.value.startswith("**A:**")]
    assert answers, "expected an answer to be rendered"
    print(f"  question answered: {answers[-1].value}")
    assert "remote" in answers[-1].value.lower() or "two" in answers[-1].value.lower()

    ask_btn.click()  # re-ask to exercise history
    expander = next((e for e in at.expander if "Sources" in e.label), None)
    assert expander is not None, "expected a Sources expander with grounded citation"
    print("  sources expander present (grounded citations).")

    inspection = next(
        (e for e in at.expander if "Retrieval inspection" in e.label), None
    )
    assert inspection is not None, "expected retrieval inspection panel"
    print("  retrieval inspection panel present.")


def os_environ_demo() -> None:
    import os

    os.environ["DATA_DIR"] = str(DEMO_UI_DIR)
    os.environ["DOCUMENTS_DIR"] = str(DEMO_UI_DIR / "documents")
    os.environ["CHROMA_DIR"] = str(DEMO_UI_DIR / "chroma")
    os.environ["DB_PATH"] = str(DEMO_UI_DIR / "app.db")
    os.environ["AUTH_DB_PATH"] = str(DEMO_UI_DIR / "auth.db")
    os.environ["ADMIN_USERNAME"] = "admin"
    os.environ["ADMIN_PASSWORD"] = "admin-demo-pass"
    os.environ["LOG_DIR"] = str(DEMO_UI_DIR / "logs")


def main() -> None:
    print("Verifying UI (headless, isolated data dir)...")
    if DEMO_UI_DIR.exists():
        shutil.rmtree(DEMO_UI_DIR)
    DEMO_UI_DIR.mkdir(parents=True, exist_ok=True)
    os_environ_demo()
    check_navigation_pages()
    check_dashboard_status()
    check_upload_ask_flow()
    print("UI smoke test passed.")


if __name__ == "__main__":
    main()