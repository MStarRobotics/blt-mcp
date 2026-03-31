"""Persistent idempotency storage for destructive tool calls."""

from __future__ import annotations

import json
import sqlite3
import threading
import time
from typing import Any


class IdempotencyStore:
    """SQLite-backed idempotency store with size-based pruning."""

    def __init__(self, db_path: str, max_items: int = 1000):
        self._db_path = db_path
        self._max_items = max_items
        self._lock = threading.Lock()
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS idempotency_records (
                    key TEXT PRIMARY KEY,
                    response_json TEXT NOT NULL,
                    created_at REAL NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_idempotency_created_at
                ON idempotency_records(created_at)
                """
            )
            conn.commit()

    def get(self, cache_key: str) -> dict[str, Any] | None:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT response_json FROM idempotency_records WHERE key = ?",
                (cache_key,),
            ).fetchone()
            if row is None:
                return None
            return json.loads(row["response_json"])

    def set(self, cache_key: str, value: dict[str, Any]) -> None:
        payload = json.dumps(value)
        now = time.time()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO idempotency_records(key, response_json, created_at)
                VALUES(?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET
                    response_json=excluded.response_json,
                    created_at=excluded.created_at
                """,
                (cache_key, payload, now),
            )
            self._prune(conn)
            conn.commit()

    def _prune(self, conn: sqlite3.Connection) -> None:
        count = conn.execute("SELECT COUNT(*) FROM idempotency_records").fetchone()[0]
        overflow = count - self._max_items
        if overflow <= 0:
            return
        conn.execute(
            """
            DELETE FROM idempotency_records
            WHERE key IN (
                SELECT key FROM idempotency_records
                ORDER BY created_at ASC
                LIMIT ?
            )
            """,
            (overflow,),
        )
