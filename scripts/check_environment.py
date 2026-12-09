#!/usr/bin/env python3
"""Print a summary of the runtime environment for the project.

Run with:
    python scripts/check_environment.py
"""

from __future__ import annotations

import platform
import shutil
import sys
from pathlib import Path

# Resolve the project root so the script works from any working directory.
_SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = _SCRIPT_DIR.parent
sys.path.insert(0, str(PROJECT_ROOT))

from app.core.config import PROJECT_ROOT as ROOT, load_settings
from app.core.ollama_check import detect_ollama

CYAN  = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED   = "\033[91m"
RESET = "\033[0m"

_USE_ASCII = sys.platform == "win32" and sys.stdout.encoding.lower() in (
    "cp1252", "latin-1", "ascii",
)


def _colored(text: str, color: str) -> str:
    if sys.stdout.isatty():
        return f"{color}{text}{RESET}"
    return text


def _print_header(title: str) -> None:
    if _USE_ASCII:
        print(f"\n=== {title} ===")
    else:
        print(f"\n{_colored('─── ' + title + ' ───', CYAN)}")


def _check_python() -> None:
    _print_header("Python")
    print(f"  Version : {platform.python_version()}")
    print(f"  Executable : {sys.executable}")
    print(f"  Platform  : {sys.platform}")


def _check_git() -> None:
    _print_header("Git")
    git = shutil.which("git")
    if git is None:
        print(f"  {_colored('Git is not on PATH.', YELLOW)}")
        return
    print(f"  Path : {git}")


def _check_ollama(base_url: str) -> None:
    _print_header("Ollama")
    info = detect_ollama(base_url)
    print(f"  Base URL : {base_url}")
    if info["running"]:
        print(f"  Status   : {_colored('running', GREEN)}")
        print(f"  Models   : {len(info['models'])}")
        for name in sorted(info["models"]):
            print(f"    - {name}")
        print(f"  Recommended : {info['recommended_model'] or 'none installed'}")
    else:
        print(f"  Status   : {_colored('not running / not reachable', RED)}")
        print(f"\n  To install Ollama, visit https://ollama.com and follow the installer.")
        print(f"  Then pull a model suitable for this machine (~7.7 GB RAM):")
        print(f"    ollama pull qwen2.5:1.5b")


def _check_data_dirs() -> None:
    _print_header("Data directories")
    for label, path in [
        ("Documents", ROOT / "data" / "documents"),
        ("ChromaDB",  ROOT / "data" / "chroma"),
        ("Logs",      ROOT / "data" / "logs"),
    ]:
        status = "exists" if path.exists() else "does not exist"
        print(f"  {label:12s} : {path} [{status}]")


def main() -> None:
    if _USE_ASCII:
        print(_colored("Private AI Knowledge Assistant - environment check", CYAN))
    else:
        print(_colored("Private AI Knowledge Assistant — environment check", CYAN))
    _check_python()
    _check_git()
    settings = load_settings()
    _check_ollama(settings.ollama_base_url)
    _check_data_dirs()
    print()


if __name__ == "__main__":
    main()