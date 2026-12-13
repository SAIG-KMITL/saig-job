import json
from types import SimpleNamespace

import pytest

import saig_job.accounts.users as users
import saig_job.daemon.service as daemon_service
import saig_job.jobs.spec as job_spec
from saig_job.core.config import JobDefaults, UserLimits
from saig_job.daemon.service import Service
from saig_job.jobs.spec import SpecError, normalize_spec
from saig_job.jobs.store import Store

USER = "alice"
LIMITS = UserLimits(max_running=2, max_queued=20, max_vram_gb=31.0, max_timeout_s=86400)


@pytest.fixture
def cfg(tmp_path):
    return SimpleNamespace(
        runner_backend="docker",
        defaults=JobDefaults(image="ubuntu:24.04", cpus=1.0, mem_gb=8.0, timeout_s=14400),
        gpu_total_gb=32.0,
        gpu_reserve_gb=1.0,
        users={},
        default_limits=LIMITS,
        mount_allowlist={},
        jobs_root=tmp_path / "jobs",
    )


@pytest.fixture
def home(tmp_path, monkeypatch):
    folder = tmp_path / "home" / USER
    folder.mkdir(parents=True)
    monkeypatch.setattr(job_spec, "user_home", lambda user: folder.resolve())
    monkeypatch.setattr(daemon_service, "user_home", lambda user: folder.resolve())
    monkeypatch.setattr(users, "user_home", lambda user: folder.resolve())
    return folder


def spec_for(workdir, cfg):
    return normalize_spec({"command": "echo hi", "vram": 4}, USER, cfg, str(workdir))


def test_workdir_inside_home_is_accepted(cfg, home):
    project = home / "proj"
    project.mkdir()
    assert spec_for(project, cfg)["workdir"] == str(project.resolve())


def test_workdir_inside_users_job_folder_is_accepted(cfg, home):
    project = cfg.jobs_root / USER / "proj"
    project.mkdir(parents=True)
    assert spec_for(project, cfg)["workdir"] == str(project.resolve())


def test_workdir_outside_home_is_rejected(cfg, home, tmp_path):
    other = tmp_path / "elsewhere"
    other.mkdir()
    with pytest.raises(SpecError, match="workdir must be inside your home folder"):
        spec_for(other, cfg)


def test_workdir_symlink_out_of_home_is_rejected(cfg, home, tmp_path):
    other = tmp_path / "elsewhere"
    other.mkdir()
    link = home / "link"
    link.symlink_to(other)
    with pytest.raises(SpecError, match="workdir must be inside your home folder"):
        spec_for(link, cfg)


def test_workdir_that_is_not_a_folder_is_rejected(cfg, home):
    with pytest.raises(SpecError, match="not a folder"):
        spec_for(home / "missing", cfg)


def test_image_field_is_rejected_with_admin_message(cfg, home):
    spec = {"command": "echo hi", "vram": 4, "image": "evil:latest"}
    with pytest.raises(SpecError, match=r"^image is set by the admin in the config; remove the image line$"):
        normalize_spec(spec, USER, cfg, str(home))


def test_timeout_over_limit_is_shown_in_hours(cfg, home):
    cfg.default_limits = UserLimits(max_running=2, max_queued=20, max_vram_gb=31.0, max_timeout_s=14400)
    spec = {"command": "echo hi", "vram": 4, "timeout": "5h"}
    with pytest.raises(SpecError) as err:
        normalize_spec(spec, USER, cfg, str(home))
    assert str(err.value) == "timeout 5 hours is above your limit of 4 hours; use 4 hours or less"


def test_spec_always_uses_the_config_image_and_no_image_key(cfg, home):
    spec = spec_for(home, cfg)
    assert "image" not in spec


def test_logs_op_reads_job_log_from_owner_home(cfg, home, tmp_path):
    store = Store(tmp_path / "saig.db")
    job_id = store.add_job(USER, {"name": "x"})
    (home / f"saig-job-{job_id}.log").write_text("hello\n")
    service = Service(SimpleNamespace(admins=()), store, runner=None, scheduler=None)

    reply = service.dispatch(f'{{"op": "logs", "id": {job_id}, "offset": 0}}'.encode(), USER)

    assert reply["ok"] and reply["data"] == "hello\n" and reply["offset"] == 6
    store.close()


def test_submit_reply_includes_log_path_from_owner_home(cfg, home, tmp_path):
    store = Store(tmp_path / "saig.db")
    service = Service(cfg, store, runner=None, scheduler=None)

    reply = service.dispatch(
        f'{{"op": "submit", "spec": {{"command": "echo hi", "vram": 4}}, "workdir": "{home}"}}'.encode(),
        USER,
    )

    assert reply["ok"]
    assert reply["log_path"] == str(home / f"saig-job-{reply['id']}.log")
    assert reply["workdir"] == str(home.resolve())
    assert reply["home"] == str(home.resolve())
    assert reply["name"] == home.name
    assert reply["vram"] == 4.0
    assert reply["cpus"] == 1.0
    assert reply["mem_gb"] == 8.0
    assert reply["timeout_s"] == 14400
    assert reply["mounts"] == []
    store.close()


def test_submit_reply_resolves_job_file_mounts(cfg, home, tmp_path):
    (cfg.jobs_root / USER).mkdir(parents=True)
    store = Store(tmp_path / "saig.db")
    service = Service(cfg, store, runner=None, scheduler=None)
    spec = {"command": "echo hi", "vram": 4, "mounts": ["out:/out"]}
    request = {"op": "submit", "spec": spec, "workdir": str(home)}

    reply = service.dispatch(json.dumps(request).encode(), USER)

    assert reply["ok"]
    assert reply["mounts"] == [f"{cfg.jobs_root / USER / 'out'}:/out:rw"]
    store.close()


def add_job(store, owner, vram, status):
    job_id = store.add_job(owner, {"name": "x", "vram": vram})
    if status != "queued":
        store.set_status(job_id, status)
    return job_id


def gpu_reply(cfg, store, user=USER):
    service = Service(cfg, store, runner=None, scheduler=None)
    return service.dispatch(b'{"op": "gpu"}', user)


def test_gpu_op_counts_card_use_and_queue_for_all_users_and_caller(cfg, tmp_path):
    store = Store(tmp_path / "saig.db")
    add_job(store, USER, 10, "running")
    add_job(store, "bob", 5, "running")
    add_job(store, USER, 4, "queued")

    reply = gpu_reply(cfg, store)

    assert reply["ok"]
    assert reply["card_gb"] == 32.0
    assert reply["reserve_gb"] == 1.0
    assert reply["jobs_gb"] == 15.0
    assert reply["free_gb"] == 32.0 - 1.0 - 15.0
    assert reply["running"] == 2
    assert reply["queued"] == 1
    assert reply["my_running"] == 1
    assert reply["my_queued"] == 1
    store.close()


def test_gpu_op_reply_has_counts_only(cfg, tmp_path):
    store = Store(tmp_path / "saig.db")
    add_job(store, "bob", 5, "running")
    add_job(store, "bob", 3, "queued")

    reply = gpu_reply(cfg, store)

    assert set(reply) == {
        "ok",
        "card_gb",
        "reserve_gb",
        "jobs_gb",
        "free_gb",
        "running",
        "queued",
        "my_running",
        "my_queued",
    }
    assert "jobs" not in reply and "owner" not in reply and "name" not in reply
    store.close()


def test_gpu_op_free_gb_never_below_zero(cfg, tmp_path):
    store = Store(tmp_path / "saig.db")
    add_job(store, USER, 20, "running")
    add_job(store, "bob", 25, "running")

    reply = gpu_reply(cfg, store)

    assert reply["jobs_gb"] == 45.0
    assert reply["free_gb"] == 0
    store.close()


def op_reply(cfg, store, request, user=USER):
    service = Service(cfg, store, runner=None, scheduler=None)
    return service.dispatch(json.dumps(request).encode(), user)


def test_status_op_returns_only_the_last_five_jobs(cfg, tmp_path):
    store = Store(tmp_path / "saig.db")
    for _ in range(7):
        add_job(store, USER, 1, "done")

    reply = op_reply(cfg, store, {"op": "status"})

    assert [job["id"] for job in reply["jobs"]] == [3, 4, 5, 6, 7]
    store.close()


def test_queue_op_lists_queued_and_running_jobs_of_every_user(cfg, tmp_path):
    store = Store(tmp_path / "saig.db")
    add_job(store, USER, 4, "running")
    add_job(store, "bob", 2, "queued")
    add_job(store, "carol", 1, "done")

    reply = op_reply(cfg, store, {"op": "queue"}, user="dave")

    assert reply["ok"]
    assert [(job["owner"], job["status"]) for job in reply["jobs"]] == [(USER, "running"), ("bob", "queued")]
    store.close()


def limits_reply(cfg, tmp_path):
    service = Service(cfg, Store(tmp_path / "saig.db"), runner=None, scheduler=None)
    return service.dispatch(b'{"op": "limits"}', USER)


def test_limits_reply_has_defaults_and_host(cfg, tmp_path, monkeypatch):
    monkeypatch.setattr(daemon_service, "host_resources", lambda: {"cpus": 12, "mem_gb": 62.7})
    reply = limits_reply(cfg, tmp_path)
    assert reply["ok"] is True
    assert reply["defaults"] == {"cpus": 1.0, "mem_gb": 8.0, "timeout_s": 14400}
    assert reply["host"] == {"cpus": 12, "mem_gb": 62.7}
    assert reply["limits"]["max_running"] == 2
    assert reply["used"] == {"queued": 0, "running": 0}


def test_limits_reply_host_is_null_when_unknown(cfg, tmp_path, monkeypatch):
    monkeypatch.setattr(daemon_service, "host_resources", lambda: {"cpus": None, "mem_gb": None})
    reply = limits_reply(cfg, tmp_path)
    assert reply["host"] == {"cpus": None, "mem_gb": None}
