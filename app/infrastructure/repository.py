"""
SQLite repository for DeploymentRecord.
"""
from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime

from app.domain.models import DeploymentIntent, DeploymentRecord, DeploymentStatus
from app.domain.ports import DeploymentRepositoryPort


class SQLiteDeploymentRepository(DeploymentRepositoryPort):
    def __init__(self, db_path: str = "agentic_deployer.db"):
        self.db_path = db_path
        self._memory_conn = sqlite3.connect(":memory:", check_same_thread=False) if db_path == ":memory:" else None
        self._init_db()

    @contextmanager
    def _get_conn(self) -> Iterator[sqlite3.Connection]:
        """Yields a connection inside a transaction (commit/rollback) and closes it.

        `with sqlite3.connect(...)` alone only commits: it never closes the
        connection, which leaks file handles in a long-running server.
        """
        if self._memory_conn:
            with self._memory_conn:
                yield self._memory_conn
            return
        conn = sqlite3.connect(self.db_path)
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _init_db(self) -> None:
        with self._get_conn() as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS deployments (
                    id TEXT PRIMARY KEY,
                    intent_json TEXT NOT NULL,
                    status TEXT NOT NULL,
                    result_url TEXT,
                    updated_at TEXT
                )
            ''')
            # Databases created before the column existed are migrated in place.
            columns = {row[1] for row in conn.execute("PRAGMA table_info(deployments)")}
            if "updated_at" not in columns:
                conn.execute("ALTER TABLE deployments ADD COLUMN updated_at TEXT")

    def save(self, record: DeploymentRecord) -> None:
        with self._get_conn() as conn:
            conn.execute('''
                INSERT OR REPLACE INTO deployments (id, intent_json, status, result_url, updated_at)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                record.id,
                record.intent.model_dump_json(),
                record.status.value,
                record.result_url,
                datetime.now(UTC).isoformat(),
            ))

    def get(self, id: str) -> DeploymentRecord | None:
        with self._get_conn() as conn:
            cursor = conn.execute(
                'SELECT intent_json, status, result_url FROM deployments WHERE id = ?',
                (id,)
            )
            row = cursor.fetchone()
            if not row:
                return None

            intent = DeploymentIntent.model_validate_json(row[0])
            status = DeploymentStatus(row[1])
            result_url = row[2]
            return DeploymentRecord(id=id, intent=intent, status=status, result_url=result_url)

    def get_all(self) -> list[DeploymentRecord]:
        with self._get_conn() as conn:
            cursor = conn.execute(
                'SELECT id, intent_json, status, result_url FROM deployments'
            )
            records = []
            for row in cursor.fetchall():
                intent = DeploymentIntent.model_validate_json(row[1])
                status = DeploymentStatus(row[2])
                result_url = row[3]
                records.append(DeploymentRecord(id=row[0], intent=intent, status=status, result_url=result_url))
            return records

    def count_by_status_since(self, since: datetime) -> dict[str, int]:
        """Counts records per status whose last transition happened at or after `since`."""
        with self._get_conn() as conn:
            cursor = conn.execute(
                "SELECT status, COUNT(*) FROM deployments WHERE updated_at >= ? GROUP BY status",
                (since.astimezone(UTC).isoformat(),),
            )
            return {status: count for status, count in cursor.fetchall()}
