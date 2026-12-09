from __future__ import annotations

import logging
import logging.handlers
from pathlib import Path

from app.core.config import APP_NAME, Settings

_LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"


def setup_logging(settings: Settings) -> None:
    """Configure application logging: console + rotating file handler.

    Called once at application startup. Technical details go to logs;
    users only ever see short, friendly error messages in the UI.
    """
    settings.ensure_data_dirs()

    level = getattr(logging, settings.log_level, logging.INFO)
    root = logging.getLogger()
    root.setLevel(level)

    formatter = logging.Formatter(_LOG_FORMAT)

    console = logging.StreamHandler()
    console.setLevel(level)
    console.setFormatter(formatter)
    root.addHandler(console)

    log_path = Path(settings.log_dir) / "app.log"
    file_handler = logging.handlers.RotatingFileHandler(
        filename=str(log_path),
        maxBytes=2_000_000,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setLevel(level)
    file_handler.setFormatter(formatter)
    root.addHandler(file_handler)

    logging.getLogger(APP_NAME).info(
        "Logging initialized (level=%s, file=%s)", settings.log_level, log_path
    )