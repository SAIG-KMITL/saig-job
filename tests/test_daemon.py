import json
from types import SimpleNamespace

import pytest

import saig_job.daemon as daemon
import saig_job.users as users
from saig_job.config import JobDefaults, UserLimits
from saig_job.store import Store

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
    monkeypatch.setattr(daemon, "user_home", lambda user: folder.resolve())
    monkeypatch.setattr(users, "user_home", lambda user: folder.resolve())
    return folder


def spec_for(workdir, cfg):
    return daemon.normalize_spec({"command": "echo hi", "vram": 4}, USER, cfg, str(workdir))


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
    with pytest.raises(daemon.SpecError, match="workdir must be inside your home folder"):
        spec_for(other, cfg)


def test_workdir_symlink_out_of_home_is_rejected(cfg, home, tmp_path):
    other = tmp_path / "elsewhere"
    other.mkdir()
    link = home / "link"
    link.symlink_to(other)
    with pytest.raises(daemon.SpecError, match="workdir must be inside your home folder"):
        spec_for(link, cfg)


def test_workdir_that_is_not_a_folder_is_rejected(cfg, home):
    with pytest.raises(daemon.SpecError, match="not a folder"):
        spec_for(home / "missing", cfg)


def test_image_field_is_rejected_with_admin_message(cfg, home):
    spec = {"command": "echo hi", "vram": 4, "image": "evil:latest"}
    with pytest.raises(daemon.SpecError, match="^image is set by the admin in the config; remove the image line$"):
        daemon.normalize_spec(spec, USER, cfg, str(home))


def test_timeout_over_limit_is_shown_in_hours(cfg, home):
    cfg.default_limits = UserLimits(max_running=2, max_queued=20, max_vram_gb=31.0, max_timeout_s=14400)
    spec = {"command": "echo hi", "vram": 4, "timeout": "5h"}
    with pytest.raises(daemon.SpecError) as err:
        daemon.normalize_spec(spec, USER, cfg, str(home))
    assert str(err.value) == "timeout 5 hours is above your limit of 4 hours; use 4 hours or less"


def test_spec_always_uses_the_config_image_and_no_image_key(cfg, home):
    spec = spec_for(home, cfg)
    assert "image" not in spec


def test_logs_op_reads_job_log_from_owner_home(cfg, home, tmp_path):
    store = Store(tmp_path / "saig.db")
    job_id = store.add_job(USER, {"name": "x"})
    (home / f"saig-job-{job_id}.log").write_text("hello\n")
    service = daemon.Service(SimpleNamespace(admins=()), store, runner=None, scheduler=None)

    reply = service.dispatch(f'{{"op": "logs", "id": {job_id}, "offset": 0}}'.encode(), USER)

    assert reply["ok"] and reply["data"] == "hello\n" and reply["offset"] == 6
    store.close()


def test_submit_reply_includes_log_path_from_owner_home(cfg, home, tmp_path):
    store = Store(tmp_path / "saig.db")
    service = daemon.Service(cfg, store, runner=None, scheduler=None)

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
    service = daemon.Service(cfg, store, runner=None, scheduler=None)
    spec = {"command": "echo hi", "vram": 4, "mounts": ["out:/out"]}
    request = {"op": "submit", "spec": spec, "workdir": str(home)}

    reply = service.dispatch(json.dumps(request).encode(), USER)

    assert reply["ok"]
    assert reply["mounts"] == [f"{cfg.jobs_root / USER / 'out'}:/out:rw"]
    store.close()
