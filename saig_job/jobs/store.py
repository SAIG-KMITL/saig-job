from __future__ import annotations

import json
import sqlite3
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from saig_job.jobs.status import ALL_STATUSES, QUEUED

# ============================
# Config
# ============================

DB_NAME = "saig-job.db"
STATUSES = ALL_STATUSES
UPDATABLE_FIELDS = ("container_id", "exit_code", "started_at", "finished_at", "error")
JOB_COLUMNS = ("id", "owner", "status", *UPDATABLE_FIELDS, "submitted_at")
BUSY_TIMEOUT_S = 5.0
SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    owner TEXT NOT NULL,
    status TEXT NOT NULL,
    spec TEXT NOT NULL,
    container_id TEXT,
    exit_code INTEGER,
    submitted_at REAL NOT NULL,
    started_at REAL,
    finished_at REAL,
    error TEXT
);
CREATE INDEX IF NOT EXISTS jobs_status ON jobs (status);
CREATE TABLE IF NOT EXISTS gpu_usage (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    owner TEXT NOT NULL,
    seconds REAL NOT NULL,
    at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS gpu_usage_owner ON gpu_usage (owner, at);
"""

# ============================
# Helpers
# ============================


def _row_to_job(row: sqlite3.Row) -> dict[str, Any]:
    job = json.loads(row["spec"])
    job.update({column: row[column] for column in JOB_COLUMNS})
    return job


# ============================
# Main logic
# ============================


class Store:
    def __init__(self, db_path: Path) -> None:
        db_path = Path(db_path)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(db_path, timeout=BUSY_TIMEOUT_S, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._lock:
            self._conn.execute("PRAGMA journal_mode = WAL")
            self._conn.executescript(SCHEMA)

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    @contextmanager
    def _write(self) -> Iterator[sqlite3.Connection]:
        with self._lock, self._conn:
            yield self._conn

    def add_job(self, owner: str, spec: dict[str, Any]) -> int:
        with self._write() as conn:
            cursor = conn.execute(
                "INSERT INTO jobs (owner, status, spec, submitted_at) VALUES (?, ?, ?, ?)",
                (owner, QUEUED, json.dumps(spec), time.time()),
            )
            return int(cursor.lastrowid)

    def get_job(self, job_id: int) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        return None if row is None else _row_to_job(row)

    def list_jobs(self, owner: str | None, statuses: tuple[str, ...] | None = None) -> list[dict[str, Any]]:
        clauses: list[str] = []
        params: list[Any] = []
        if owner is not None:
            clauses.append("owner = ?")
            params.append(owner)
        if statuses is not None:
            clauses.append(f"status IN ({', '.join('?' * len(statuses))})")
            params.extend(statuses)
        where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        with self._lock:
            rows = self._conn.execute(f"SELECT * FROM jobs{where} ORDER BY id", params).fetchall()
        return [_row_to_job(row) for row in rows]

    def set_status(self, job_id: int, status: str, **fields: Any) -> None:
        if status not in STATUSES:
            raise ValueError(f"unknown status: {status!r}")
        unknown = sorted(set(fields) - set(UPDATABLE_FIELDS))
        if unknown:
            raise ValueError(f"cannot set job field(s): {', '.join(unknown)}")
        assignments = ["status = ?", *(f"{name} = ?" for name in fields)]
        params = [status, *fields.values(), job_id]
        with self._write() as conn:
            cursor = conn.execute(f"UPDATE jobs SET {', '.join(assignments)} WHERE id = ?", params)
            if cursor.rowcount == 0:
                raise KeyError(job_id)

    def add_gpu_seconds(self, owner: str, seconds: float, at: float) -> None:
        with self._write() as conn:
            conn.execute("INSERT INTO gpu_usage (owner, seconds, at) VALUES (?, ?, ?)", (owner, seconds, at))

    def gpu_usage(self, owner: str) -> list[tuple[float, float]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT seconds, at FROM gpu_usage WHERE owner = ? ORDER BY at", (owner,)
            ).fetchall()
        return [(row["seconds"], row["at"]) for row in rows]
