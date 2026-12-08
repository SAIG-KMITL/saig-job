import sqlite3

import pytest

from saig_job.jobs.store import Store


@pytest.fixture
def store(tmp_path):
    db = Store(tmp_path / "state" / "saig.db")
    yield db
    db.close()


def test_add_job_is_queued_and_flattens_spec(store):
    job_id = store.add_job("alice", {"name": "train", "vram": 12, "env": {"WANDB_MODE": "offline"}})
    job = store.get_job(job_id)

    assert job["id"] == job_id
    assert job["owner"] == "alice"
    assert job["status"] == "queued"
    assert job["vram"] == 12
    assert job["env"] == {"WANDB_MODE": "offline"}
    assert isinstance(job["submitted_at"], float)
    assert job["container_id"] is None


def test_get_job_missing_returns_none(store):
    assert store.get_job(999) is None


def test_set_status_updates_fields(store):
    job_id = store.add_job("alice", {"vram": 4})
    store.set_status(job_id, "running", container_id="abc", started_at=10.0)
    store.set_status(job_id, "done", exit_code=0, finished_at=20.0)
    job = store.get_job(job_id)

    assert job["status"] == "done"
    assert job["container_id"] == "abc"
    assert job["started_at"] == 10.0
    assert job["exit_code"] == 0
    assert job["finished_at"] == 20.0


def test_set_status_rejects_unknown_status(store):
    job_id = store.add_job("alice", {"vram": 4})
    with pytest.raises(ValueError):
        store.set_status(job_id, "paused")


def test_set_status_rejects_unknown_field(store):
    job_id = store.add_job("alice", {"vram": 4})
    with pytest.raises(ValueError, match="vram"):
        store.set_status(job_id, "running", vram=40)


def test_set_status_missing_job_raises(store):
    with pytest.raises(KeyError):
        store.set_status(999, "running")


def test_list_jobs_filters_by_owner_and_status(store):
    first = store.add_job("alice", {"vram": 4})
    store.add_job("bob", {"vram": 4})
    store.set_status(first, "running")

    assert [job["owner"] for job in store.list_jobs(None)] == ["alice", "bob"]
    assert [job["owner"] for job in store.list_jobs("bob")] == ["bob"]
    assert [job["id"] for job in store.list_jobs(None, ("running",))] == [first]
    assert store.list_jobs("bob", ("running",)) == []


def test_gpu_usage_rows_per_owner(store):
    store.add_gpu_seconds("alice", 30.0, 100.0)
    store.add_gpu_seconds("alice", 12.5, 200.0)
    store.add_gpu_seconds("bob", 5.0, 150.0)

    assert store.gpu_usage("alice") == [(30.0, 100.0), (12.5, 200.0)]
    assert store.gpu_usage("bob") == [(5.0, 150.0)]
    assert store.gpu_usage("carol") == []


def test_database_uses_wal_and_survives_reopen(tmp_path):
    db_path = tmp_path / "saig.db"
    first = Store(db_path)
    job_id = first.add_job("bob", {"vram": 4})
    first.close()

    reopened = Store(db_path)
    assert reopened.get_job(job_id)["owner"] == "bob"
    reopened.close()

    with sqlite3.connect(db_path) as conn:
        assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
