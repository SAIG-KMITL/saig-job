from pathlib import Path
from types import SimpleNamespace

import pytest

import saig_job.daemon as daemon
from saig_job.config import JobDefaults, UserLimits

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
