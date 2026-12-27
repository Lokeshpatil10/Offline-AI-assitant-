#!/usr/bin/env python3
"""Offline admin password reset (recovery tool).

The stored password is a one-way PBKDF2 hash, so a forgotten password
cannot be recovered — it can only be replaced. This script updates the
hash for an existing user directly in the auth database.

Usage:
    python scripts/reset_admin_password.py                 # prompts (safe)
    python scripts/reset_admin_password.py --password ...   # non-interactive
"""

from __future__ import annotations

import argparse
import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.auth.repository import AuthRepository  # noqa: E402
from app.core.config import load_settings  # noqa: E402


def main() -> int:
    settings = load_settings()
    parser = argparse.ArgumentParser(description="Reset a user's password.")
    parser.add_argument(
        "--username",
        default=settings.admin_username,
        help="Existing username (default: %(default)s)",
    )
    parser.add_argument(
        "--password",
        help="New password (omit to be prompted without echoing)",
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Skip the confirmation prompt (for scripts/tests)",
    )
    args = parser.parse_args()

    repo = AuthRepository(settings.auth_db_path)
    record = repo.find_by_username(args.username.strip())
    if record is None:
        print(f"No user named '{args.username}' in {settings.auth_db_path}.")
        return 1

    password = args.password
    if not password:
        password = getpass.getpass(f"New password for '{args.username}': ")
        confirm = getpass.getpass("Confirm new password: ")
        if password != confirm:
            print("Passwords do not match.")
            return 1
    if not password:
        print("Password cannot be empty.")
        return 1

    if not args.yes:
        print(
            f"About to replace the password for '{record['username']}' "
            f"({record['role']}) in {settings.auth_db_path}."
        )
        if input("Continue? [y/N] ").strip().lower() not in ("y", "yes"):
            print("Aborted.")
            return 1

    repo.set_password(record["user_id"], password)
    print(f"Password updated for '{record['username']}'.")

    try:
        repo.verify_credentials(record["username"], password)
    except Exception:
        print("Warning: verification failed after update.")
        return 1
    print("Verified: the new password authenticates successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
