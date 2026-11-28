"""Durable API records using PostgreSQL in deployments or SQLite for local demos."""
from __future__ import annotations

import json
import os
import sqlite3
import threading
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


class InvestigationStore:
    def __init__(self, database_url: str):
        self.database_url = database_url
        self._lock = threading.Lock()
        self._initialized = False
        if database_url.startswith("sqlite:///"):
            path = Path(database_url.removeprefix("sqlite:///"))
            # a relative path is relative to the repository, not to wherever the API was started
            self._sqlite_path = path if path.is_absolute() else ROOT / path
            self._postgres = False
        elif database_url.startswith(("postgresql://", "postgres://")):
            self._sqlite_path = None
            self._postgres = True
        else:
            raise ValueError("INVESTIGATOR_DATABASE_URL must use sqlite:/// or postgresql://")

    @property
    def backend(self) -> str:
        return "postgres" if self._postgres else "sqlite"

    @classmethod
    def from_env(cls) -> InvestigationStore:
        url = os.environ.get("INVESTIGATOR_DATABASE_URL", "sqlite:///results/live/investigations.db")
        return cls(url)

    def _connect(self):
        if self._postgres:
            try:
                import psycopg
            except ImportError as error:
                raise RuntimeError(
                    "PostgreSQL storage requires psycopg; install the project web dependencies."
                ) from error
            return psycopg.connect(self.database_url)
        assert self._sqlite_path is not None
        self._sqlite_path.parent.mkdir(parents=True, exist_ok=True)
        return sqlite3.connect(self._sqlite_path, timeout=10)

    @contextmanager
    def _transaction(self) -> Generator[Any, None, None]:
        connection = self._connect()
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def initialize(self) -> None:
        with self._lock:
            if self._initialized:
                return
            with self._transaction() as connection:
                if self._postgres:
                    connection.execute(
                        """
                        CREATE TABLE IF NOT EXISTS investigations (
                            id TEXT PRIMARY KEY,
                            payload JSONB NOT NULL,
                            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                        )
                        """
                    )
                else:
                    connection.execute(
                        """
                        CREATE TABLE IF NOT EXISTS investigations (
                            id TEXT PRIMARY KEY,
                            payload TEXT NOT NULL,
                            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                        )
                        """
                    )
            self._initialized = True

    def save(self, investigation_id: str, payload: dict[str, Any]) -> None:
        self.initialize()
        encoded = json.dumps(payload, ensure_ascii=False, default=str)
        with self._transaction() as connection:
            if self._postgres:
                connection.execute(
                    """
                    INSERT INTO investigations (id, payload, updated_at)
                    VALUES (%s, %s::jsonb, NOW())
                    ON CONFLICT (id) DO UPDATE
                    SET payload = EXCLUDED.payload, updated_at = NOW()
                    """,
                    (investigation_id, encoded),
                )
            else:
                connection.execute(
                    """
                    INSERT INTO investigations (id, payload)
                    VALUES (?, ?)
                    ON CONFLICT(id) DO UPDATE SET
                        payload = excluded.payload,
                        updated_at = CURRENT_TIMESTAMP
                    """,
                    (investigation_id, encoded),
                )

    def get(self, investigation_id: str) -> dict[str, Any] | None:
        self.initialize()
        with self._transaction() as connection:
            cursor = connection.execute(
                "SELECT payload FROM investigations WHERE id = %s" if self._postgres
                else "SELECT payload FROM investigations WHERE id = ?",
                (investigation_id,),
            )
            row = cursor.fetchone()
        if row is None:
            return None
        return row[0] if isinstance(row[0], dict) else json.loads(row[0])

    def list(self) -> list[dict[str, Any]]:
        self.initialize()
        with self._transaction() as connection:
            cursor = connection.execute(
                "SELECT payload FROM investigations ORDER BY updated_at DESC"
            )
            rows = cursor.fetchall()
        return [row[0] if isinstance(row[0], dict) else json.loads(row[0]) for row in rows]
