from __future__ import annotations

import logging
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger(__name__)


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass(frozen=True)
class DocumentRecord:
    document_id: str
    filename: str
    file_path: str | None
    file_hash: str
    num_pages: int
    num_chunks: int
    status: str
    created_at: str
    updated_at: str


class DocumentRepository:
    """SQLite-backed storage for document records.

    Used for duplicate detection (file hash) and document management.
    Kept separate from the vector store — ChromaDB stores embeddings,
    this stores application-level document metadata.
    """

    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _initialize(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS documents (
                    document_id TEXT PRIMARY KEY,
                    filename TEXT NOT NULL,
                    file_path TEXT,
                    file_hash TEXT NOT NULL UNIQUE,
                    num_pages INTEGER NOT NULL DEFAULT 0,
                    num_chunks INTEGER NOT NULL DEFAULT 0,
                    status TEXT NOT NULL DEFAULT 'indexed',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    @staticmethod
    def _row_to_record(row: sqlite3.Row) -> DocumentRecord:
        return DocumentRecord(
            document_id=row["document_id"],
            filename=row["filename"],
            file_path=row["file_path"],
            file_hash=row["file_hash"],
            num_pages=row["num_pages"],
            num_chunks=row["num_chunks"],
            status=row["status"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def find_by_hash(self, file_hash: str) -> DocumentRecord | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM documents WHERE file_hash = ?", (file_hash,)
            ).fetchone()
        return self._row_to_record(row) if row else None

    def find_by_id(self, document_id: str) -> DocumentRecord | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM documents WHERE document_id = ?", (document_id,)
            ).fetchone()
        return self._row_to_record(row) if row else None

    def list_all(self) -> list[DocumentRecord]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM documents ORDER BY created_at DESC"
            ).fetchall()
        return [self._row_to_record(row) for row in rows]

    def insert(self, record: DocumentRecord) -> DocumentRecord:
        now = _utcnow()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO documents (
                    document_id, filename, file_path, file_hash,
                    num_pages, num_chunks, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.document_id,
                    record.filename,
                    record.file_path,
                    record.file_hash,
                    record.num_pages,
                    record.num_chunks,
                    record.status,
                    now,
                    now,
                ),
            )
            conn.commit()
        return DocumentRecord(
            document_id=record.document_id,
            filename=record.filename,
            file_path=record.file_path,
            file_hash=record.file_hash,
            num_pages=record.num_pages,
            num_chunks=record.num_chunks,
            status=record.status,
            created_at=now,
            updated_at=now,
        )

    def delete(self, document_id: str) -> bool:
        with self._connect() as conn:
            cursor = conn.execute(
                "DELETE FROM documents WHERE document_id = ?", (document_id,)
            )
            conn.commit()
            return cursor.rowcount > 0