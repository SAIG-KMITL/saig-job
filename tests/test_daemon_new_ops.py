import json
from types import SimpleNamespace

import pytest

import saig_job.accounts.users as users
from saig_job.core.config import UserLimits
from saig_job.daemon.service import Service
from saig_job.jobs.store import Store

ALICE = "alice"
BOB = "bob"
ADMIN = "root"
LIMITS = UserLimits(max_running=2, max_queued=20, max_vram_gb=31.0, max_timeout_s=86400)


@pytest.fixture
def cfg(tmp_path, monkeypatch):
    monkeypatch.setattr(users, "user_home", lambda user: tmp_path / "home" / user)
    return SimpleNamespace(
        admins=(ADMIN,),
        users={},
        default_limits=LIMITS,
        jobs_root=tmp_path / "jobs",
    )


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "saig.db")


def dispatch(cfg, store, request, user):
    service = Service(cfg, store, runner=None, scheduler=None)
    return service.dispatch(json.dumps(request).encode(), user)


def add_jobs(store, owner, count):
    return [store.add_job(owner, {"name": f"job-{n}"}) for n in range(count)]


def test_status_defaults_to_last_five(cfg, store):
    ids = add_jobs(store, ALICE, 7)
    reply = dispatch(cfg, store, {"op": "status"}, ALICE)
    assert [job["id"] for job in reply["jobs"]] == ids[-5:]


def test_status_without_limit_returns_every_job(cfg, store):
    ids = add_jobs(store, ALICE, 7)
    reply = dispatch(cfg, store, {"op": "status", "limit": None}, ALICE)
    assert [job["id"] for job in reply["jobs"]] == ids


def test_status_with_limit_returns_last_n(cfg, store):
    ids = add_jobs(store, ALICE, 7)
    reply = dispatch(cfg, store, {"op": "status", "limit": 2}, ALICE)
    assert [job["id"] for job in reply["jobs"]] == ids[-2:]


def test_status_with_zero_limit_returns_nothing(cfg, store):
    add_jobs(store, ALICE, 3)
    reply = dispatch(cfg, store, {"op": "status", "limit": 0}, ALICE)
    assert reply == {"ok": True, "jobs": []}


def test_status_rejects_negative_limit(cfg, store):
    reply = dispatch(cfg, store, {"op": "status", "limit": -1}, ALICE)
    assert reply == {"ok": False, "error": "limit must be 0 or more"}


def test_status_rejects_non_number_limit(cfg, store):
    reply = dispatch(cfg, store, {"op": "status", "limit": "many"}, ALICE)
    assert reply == {"ok": False, "error": "limit must be a number"}


def test_job_returns_full_row_for_owner(cfg, store):
    job_id = store.add_job(ALICE, {"name": "train", "vram": 4})
    reply = dispatch(cfg, store, {"op": "job", "id": job_id}, ALICE)
    assert reply["ok"] is True
    assert reply["job"]["id"] == job_id
    assert reply["job"]["name"] == "train"
    assert reply["job"]["vram"] == 4
    assert reply["job"]["status"] == "queued"


def test_job_returns_any_owner_for_admin(cfg, store):
    job_id = store.add_job(ALICE, {"name": "train"})
    reply = dispatch(cfg, store, {"op": "job", "id": job_id}, ADMIN)
    assert reply["job"]["owner"] == ALICE


def test_job_hides_other_users_job(cfg, store):
    job_id = store.add_job(ALICE, {"name": "train"})
    reply = dispatch(cfg, store, {"op": "job", "id": job_id}, BOB)
    assert reply["ok"] is False
    assert reply["error"].startswith(f"There is no job {job_id}")


def test_job_missing_id_is_no_such_job(cfg, store):
    reply = dispatch(cfg, store, {"op": "job", "id": 999}, ALICE)
    assert reply["error"].startswith("There is no job 999")


def test_job_without_id_is_rejected(cfg, store):
    reply = dispatch(cfg, store, {"op": "job"}, ALICE)
    assert reply == {"ok": False, "error": "id must be a number"}


def test_gpu_history_returns_own_points_since_time(cfg, store):
    store.add_gpu_seconds(ALICE, 30.0, 100.0)
    store.add_gpu_seconds(ALICE, 12.5, 200.0)
    store.add_gpu_seconds(BOB, 5.0, 300.0)
    reply = dispatch(cfg, store, {"op": "gpu_history", "since": 150}, ALICE)
    assert reply == {"ok": True, "points": [{"t": 200.0, "seconds": 12.5}]}


def test_gpu_history_without_since_returns_all_own_points(cfg, store):
    store.add_gpu_seconds(ALICE, 30.0, 100.0)
    store.add_gpu_seconds(BOB, 5.0, 150.0)
    reply = dispatch(cfg, store, {"op": "gpu_history"}, ALICE)
    assert reply["points"] == [{"t": 100.0, "seconds": 30.0}]


def test_limits_returns_effective_limits_and_used_counts(cfg, store):
    ids = add_jobs(store, ALICE, 3)
    store.set_status(ids[0], "running", started_at=1.0)
    store.add_job(BOB, {"name": "other"})
    reply = dispatch(cfg, store, {"op": "limits"}, ALICE)
    assert reply == {
        "ok": True,
        "limits": {"max_running": 2, "max_queued": 20, "max_vram_gb": 31.0, "max_timeout_s": 86400},
        "used": {"queued": 2, "running": 1},
    }


def test_limits_uses_user_override(cfg, store):
    cfg.users = {ALICE: UserLimits(max_running=9, max_queued=1, max_vram_gb=8.0, max_timeout_s=60)}
    reply = dispatch(cfg, store, {"op": "limits"}, ALICE)
    assert reply["limits"]["max_running"] == 9
    assert reply["used"] == {"queued": 0, "running": 0}
