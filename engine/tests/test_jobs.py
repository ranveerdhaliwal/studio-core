"""Tests for durable local job storage."""

import json
import sqlite3
import time

import pytest

from studio_core.jobs import JobStore
from studio_core.models import JobStatus


def test_schema_initialization_is_idempotent(tmp_path):
    first = JobStore(tmp_path / "shared")
    second = JobStore(tmp_path / "shared")

    assert first.db_path == second.db_path
    assert first.db_path.is_file()
    with sqlite3.connect(first.db_path) as connection:
        columns = {row[1] for row in connection.execute("PRAGMA table_info(jobs)")}
    assert {"job_id", "status", "args_json", "result_json", "progress_json"} <= columns


def test_round_trip_persists_across_store_instances(tmp_path):
    root = tmp_path / "shared"
    created = JobStore(root).create("analyze", {"source_id": "song"})

    loaded = JobStore(root).get(created.job_id)

    assert loaded == created


def test_json_fields_round_trip(tmp_path):
    store = JobStore(tmp_path)
    created = store.create("generate", {"nested": [1, {"enabled": True}]})
    updated = store.transition(
        created.job_id,
        JobStatus.RUNNING,
        progress={"percent": 25, "phase": "render"},
    )
    completed = store.transition(
        updated.job_id,
        JobStatus.COMPLETED,
        result={"files": ["loop.wav"], "duration": 8.0},
    )

    assert completed.args == {"nested": [1, {"enabled": True}]}
    assert completed.progress == {"percent": 25, "phase": "render"}
    assert completed.result == {"files": ["loop.wav"], "duration": 8.0}


def test_error_is_stored_as_json_and_round_trips(tmp_path):
    store = JobStore(tmp_path)
    created = store.create("work")

    with sqlite3.connect(store.db_path) as connection:
        stored_result, stored_error = connection.execute(
            "SELECT result_json, error FROM jobs WHERE job_id = ?",
            (created.job_id,),
        ).fetchone()

    assert json.loads(stored_result) is None
    assert json.loads(stored_error) is None

    failed = store.transition(created.job_id, JobStatus.FAILED, error="boom: retry later")

    with sqlite3.connect(store.db_path) as connection:
        stored_error = connection.execute(
            "SELECT error FROM jobs WHERE job_id = ?",
            (created.job_id,),
        ).fetchone()[0]

    assert json.loads(stored_error) == "boom: retry later"
    assert store.get(created.job_id).error == failed.error == "boom: retry later"


def test_list_orders_newest_first_and_applies_positive_limit(tmp_path):
    store = JobStore(tmp_path)
    older = store.create("older")
    time.sleep(0.001)
    newer = store.create("newer")

    jobs = store.list(limit=1)

    assert [job.job_id for job in jobs] == [newer.job_id]
    assert store.list()[1].job_id == older.job_id
    with pytest.raises(ValueError, match="positive"):
        store.list(limit=0)


def test_valid_transitions(tmp_path):
    store = JobStore(tmp_path)
    job = store.create("work")

    running = store.transition(job.job_id, JobStatus.RUNNING)
    failed = store.transition(running.job_id, JobStatus.FAILED, error="boom")

    assert running.status == JobStatus.RUNNING
    assert failed.status == JobStatus.FAILED
    assert failed.error == "boom"


def test_invalid_transitions_are_rejected(tmp_path):
    store = JobStore(tmp_path)
    pending = store.create("work")

    with pytest.raises(ValueError):
        store.transition(pending.job_id, JobStatus.COMPLETED)

    completed = store.transition(pending.job_id, JobStatus.RUNNING)
    completed = store.transition(completed.job_id, JobStatus.COMPLETED)
    with pytest.raises(ValueError):
        store.transition(completed.job_id, JobStatus.FAILED)


def test_missing_job_lookup(tmp_path):
    store = JobStore(tmp_path)

    assert store.get("missing") is None
    with pytest.raises(KeyError):
        store.transition("missing", JobStatus.RUNNING)


def test_transition_rejects_zero_row_conditional_update(tmp_path, monkeypatch):
    store = JobStore(tmp_path)
    job = store.create("work")
    original_connect = store._connect

    class ZeroRowCursor:
        rowcount = 0

    class ZeroRowUpdateConnection:
        def __init__(self, connection):
            self.connection = connection

        def __enter__(self):
            self.connection.__enter__()
            return self

        def __exit__(self, *args):
            return self.connection.__exit__(*args)

        def execute(self, query, parameters=()):
            if query.lstrip().startswith("UPDATE jobs"):
                return ZeroRowCursor()
            return self.connection.execute(query, parameters)

        def close(self):
            self.connection.close()

    monkeypatch.setattr(
        store,
        "_connect",
        lambda: ZeroRowUpdateConnection(original_connect()),
    )

    with pytest.raises(RuntimeError, match="Job transition conflict"):
        store.transition(job.job_id, JobStatus.RUNNING)

    assert store.get(job.job_id).status == JobStatus.PENDING


def test_update_progress_replaces_json_and_refreshes_timestamp(tmp_path, monkeypatch):
    store = JobStore(tmp_path)
    job = store.create("work")
    running = store.transition(job.job_id, JobStatus.RUNNING)
    monkeypatch.setattr(store, "_timestamp", lambda: "2026-01-02T03:04:05+00:00")

    updated = store.update_progress(
        running.job_id,
        {"percent": 42, "phase": "render", "nested": {"ready": True}},
    )

    assert updated.status == JobStatus.RUNNING
    assert updated.progress == {
        "percent": 42,
        "phase": "render",
        "nested": {"ready": True},
    }
    assert updated.updated_at.isoformat() == "2026-01-02T03:04:05+00:00"
    assert store.get(job.job_id) == updated


@pytest.mark.parametrize("status", [JobStatus.COMPLETED, JobStatus.FAILED])
def test_update_progress_rejects_terminal_jobs(tmp_path, status):
    store = JobStore(tmp_path)
    job = store.create("work")
    if status is JobStatus.COMPLETED:
        store.transition(job.job_id, JobStatus.RUNNING)
    store.transition(job.job_id, status)

    with pytest.raises(ValueError, match="terminal"):
        store.update_progress(job.job_id, {"percent": 99})


def test_update_progress_rejects_missing_job(tmp_path):
    with pytest.raises(KeyError):
        JobStore(tmp_path).update_progress("missing", {})


def test_recover_interrupted_marks_only_running_jobs(tmp_path, monkeypatch):
    store = JobStore(tmp_path)
    pending = store.create("pending")
    running_one = store.create("running-one")
    running_two = store.create("running-two")
    completed = store.create("completed")
    store.transition(running_one.job_id, JobStatus.RUNNING)
    store.transition(running_two.job_id, JobStatus.RUNNING)
    store.transition(completed.job_id, JobStatus.RUNNING)
    store.transition(completed.job_id, JobStatus.COMPLETED)
    monkeypatch.setattr(store, "_timestamp", lambda: "2026-01-02T03:04:05+00:00")

    assert store.recover_interrupted("restart detected") == 2
    assert store.get(pending.job_id).status is JobStatus.PENDING
    assert store.get(running_one.job_id).error == "restart detected"
    assert store.get(running_two.job_id).error == "restart detected"
    assert store.get(completed.job_id).status is JobStatus.COMPLETED

    with pytest.raises(ValueError, match="non-empty"):
        store.recover_interrupted(" ")


def test_prune_removes_old_terminal_jobs_but_preserves_active_jobs(tmp_path):
    store = JobStore(tmp_path)
    oldest_terminal = store.create("oldest-terminal")
    active = store.create("active")
    newest_terminal = store.create("newest-terminal")
    store.transition(oldest_terminal.job_id, JobStatus.RUNNING)
    store.transition(oldest_terminal.job_id, JobStatus.FAILED, error="old")
    store.transition(active.job_id, JobStatus.RUNNING)
    store.transition(newest_terminal.job_id, JobStatus.RUNNING)
    store.transition(newest_terminal.job_id, JobStatus.COMPLETED)

    assert store.prune(2) == 1
    assert store.get(oldest_terminal.job_id) is None
    assert store.get(active.job_id).status is JobStatus.RUNNING
    assert store.get(newest_terminal.job_id).status is JobStatus.COMPLETED

    with pytest.raises(ValueError, match="positive"):
        store.prune(0)
