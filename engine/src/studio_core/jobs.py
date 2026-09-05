"""Durable local storage for API job records."""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from studio_core.config import Settings, get_settings
from studio_core.models import JobRecord, JobStatus


class JobStore:
    """Persist job records in a SQLite database under the shared root."""

    def __init__(self, settings_or_root: Settings | Path | str | None = None) -> None:
        if isinstance(settings_or_root, Settings):
            shared_root = settings_or_root.studio_shared_root
        elif settings_or_root is None:
            shared_root = get_settings().studio_shared_root
        else:
            shared_root = Path(settings_or_root)

        self.jobs_dir = Path(shared_root) / "jobs"
        self.db_path = self.jobs_dir / "jobs.sqlite3"
        self.jobs_dir.mkdir(parents=True, exist_ok=True)
        self._initialize_schema()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize_schema(self) -> None:
        connection = self._connect()
        try:
            with connection:
                connection.execute(
                    """
                    CREATE TABLE IF NOT EXISTS jobs (
                        job_id TEXT PRIMARY KEY,
                        status TEXT NOT NULL,
                        command TEXT NOT NULL,
                        args_json TEXT NOT NULL,
                        result_json TEXT,
                        error TEXT,
                        progress_json TEXT NOT NULL,
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL
                    )
                    """
                )
        finally:
            connection.close()

    @staticmethod
    def _json(value: Any) -> str:
        return json.dumps(value, ensure_ascii=False, allow_nan=False)

    @staticmethod
    def _timestamp() -> str:
        return datetime.now(timezone.utc).isoformat()

    @classmethod
    def _from_row(cls, row: sqlite3.Row) -> JobRecord:
        return JobRecord.model_validate(
            {
                "job_id": row["job_id"],
                "status": row["status"],
                "command": row["command"],
                "args": json.loads(row["args_json"]),
                "result": json.loads(row["result_json"]) if row["result_json"] is not None else None,
                "error": json.loads(row["error"]) if row["error"] is not None else None,
                "progress": json.loads(row["progress_json"]),
                "created_at": row["created_at"],
                "updated_at": row["updated_at"],
            }
        )

    def create(self, command: str, args: dict[str, Any] | None = None) -> JobRecord:
        """Create and persist a pending job."""
        now = self._timestamp()
        job = JobRecord(
            job_id=uuid.uuid4().hex[:12],
            command=command,
            args=args or {},
            created_at=now,
            updated_at=now,
        )
        connection = self._connect()
        try:
            with connection:
                connection.execute(
                    """
                    INSERT INTO jobs (
                        job_id, status, command, args_json, result_json, error,
                        progress_json, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        job.job_id,
                        job.status.value,
                        job.command,
                        self._json(job.args),
                        self._json(job.result),
                        self._json(job.error),
                        self._json(job.progress),
                        job.created_at.isoformat(),
                        job.updated_at.isoformat(),
                    ),
                )
        finally:
            connection.close()
        return job

    def get(self, job_id: str) -> JobRecord | None:
        """Return a job by ID, or ``None`` when it does not exist."""
        connection = self._connect()
        try:
            row = connection.execute(
                "SELECT * FROM jobs WHERE job_id = ?",
                (job_id,),
            ).fetchone()
        finally:
            connection.close()
        return self._from_row(row) if row is not None else None

    def list(self, limit: int | None = None) -> list[JobRecord]:
        """Return jobs newest first, optionally constrained by a positive limit."""
        if limit is not None and limit <= 0:
            raise ValueError("limit must be positive")

        connection = self._connect()
        try:
            query = "SELECT * FROM jobs ORDER BY created_at DESC, job_id DESC"
            params: tuple[int, ...] = ()
            if limit is not None:
                query += " LIMIT ?"
                params = (limit,)
            rows = connection.execute(query, params).fetchall()
        finally:
            connection.close()
        return [self._from_row(row) for row in rows]

    def transition(
        self,
        job_id: str,
        status: JobStatus | str,
        *,
        result: dict[str, Any] | None = None,
        error: str | None = None,
        progress: dict[str, Any] | None = None,
    ) -> JobRecord:
        """Apply one validated state transition and return the updated job."""
        next_status = JobStatus(status)
        connection = self._connect()
        try:
            with connection:
                row = connection.execute(
                    "SELECT * FROM jobs WHERE job_id = ?",
                    (job_id,),
                ).fetchone()
                if row is None:
                    raise KeyError(f"Job '{job_id}' not found")

                current_status = JobStatus(row["status"])
                allowed = {
                    JobStatus.PENDING: {JobStatus.RUNNING, JobStatus.FAILED},
                    JobStatus.RUNNING: {JobStatus.COMPLETED, JobStatus.FAILED},
                    JobStatus.COMPLETED: set(),
                    JobStatus.FAILED: set(),
                }
                if next_status not in allowed[current_status]:
                    raise ValueError(
                        f"Cannot transition job '{job_id}' from "
                        f"{current_status.value} to {next_status.value}"
                    )

                updated_at = self._timestamp()
                current_error = (
                    json.loads(row["error"]) if row["error"] is not None else None
                )
                update_cursor = connection.execute(
                    """
                    UPDATE jobs
                    SET status = ?, result_json = ?, error = ?, progress_json = ?, updated_at = ?
                    WHERE job_id = ? AND status = ?
                    """,
                    (
                        next_status.value,
                        row["result_json"] if result is None else self._json(result),
                        self._json(current_error if error is None else error),
                        row["progress_json"] if progress is None else self._json(progress),
                        updated_at,
                        job_id,
                        current_status.value,
                    ),
                )
                if update_cursor.rowcount != 1:
                    raise RuntimeError(
                        f"Job transition conflict for '{job_id}': "
                        f"could not transition from {current_status.value} "
                        f"to {next_status.value}"
                    )
                updated = connection.execute(
                    "SELECT * FROM jobs WHERE job_id = ?",
                    (job_id,),
                ).fetchone()
        finally:
            connection.close()
        return self._from_row(updated)

    def update_progress(self, job_id: str, progress: dict[str, Any]) -> JobRecord:
        """Replace a non-terminal job's progress and return the updated job."""
        connection = self._connect()
        try:
            with connection:
                row = connection.execute(
                    "SELECT status FROM jobs WHERE job_id = ?",
                    (job_id,),
                ).fetchone()
                if row is None:
                    raise KeyError(f"Job '{job_id}' not found")

                current_status = JobStatus(row["status"])
                if current_status in {JobStatus.COMPLETED, JobStatus.FAILED}:
                    raise ValueError(
                        f"Cannot update progress for terminal job '{job_id}'"
                    )

                updated_at = self._timestamp()
                update_cursor = connection.execute(
                    """
                    UPDATE jobs
                    SET progress_json = ?, updated_at = ?
                    WHERE job_id = ? AND status IN (?, ?)
                    """,
                    (
                        self._json(progress),
                        updated_at,
                        job_id,
                        JobStatus.PENDING.value,
                        JobStatus.RUNNING.value,
                    ),
                )
                if update_cursor.rowcount != 1:
                    raise RuntimeError(f"Job progress conflict for '{job_id}'")
                updated = connection.execute(
                    "SELECT * FROM jobs WHERE job_id = ?",
                    (job_id,),
                ).fetchone()
        finally:
            connection.close()
        return self._from_row(updated)

    def recover_interrupted(self, message: str = "Application restarted") -> int:
        """Mark every running job as failed after an application restart."""
        if not isinstance(message, str) or not message.strip():
            raise ValueError("message must be non-empty")

        connection = self._connect()
        try:
            with connection:
                cursor = connection.execute(
                    """
                    UPDATE jobs
                    SET status = ?, error = ?, updated_at = ?
                    WHERE status = ?
                    """,
                    (
                        JobStatus.FAILED.value,
                        self._json(message),
                        self._timestamp(),
                        JobStatus.RUNNING.value,
                    ),
                )
                return cursor.rowcount
        finally:
            connection.close()

    def prune(self, limit: int) -> int:
        """Delete terminal jobs older than the newest overall history window."""
        if limit <= 0:
            raise ValueError("limit must be positive")

        connection = self._connect()
        try:
            with connection:
                cursor = connection.execute(
                    """
                    DELETE FROM jobs
                    WHERE status IN (?, ?)
                      AND job_id NOT IN (
                          SELECT job_id
                          FROM jobs
                          ORDER BY created_at DESC, job_id DESC
                          LIMIT ?
                      )
                    """,
                    (
                        JobStatus.COMPLETED.value,
                        JobStatus.FAILED.value,
                        limit,
                    ),
                )
                return cursor.rowcount
        finally:
            connection.close()
