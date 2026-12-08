import os
import pwd
import socket
from pathlib import Path
from types import SimpleNamespace

import pytest

import saig_job.accounts.users as users
from saig_job.accounts.users import (
    chown_to_owner,
    is_admin,
    job_log_path,
    limits_for,
    peer_uid,
    resolve_mounts,
    username_for_uid,
)


def make_cfg(tmp_path: Path) -> SimpleNamespace:
    datasets = tmp_path / "datasets"
    datasets.mkdir()
    return SimpleNamespace(
        jobs_root=tmp_path / "jobs",
        mount_allowlist={"datasets": str(datasets)},
        admins=("root-admin",),
        users={"alice": "alice-limits"},
        default_limits="default-limits",
    )


@pytest.fixture
def cfg(tmp_path: Path) -> SimpleNamespace:
    (tmp_path / "jobs" / "alice").mkdir(parents=True)
    (tmp_path / "jobs" / "bob").mkdir(parents=True)
    return make_cfg(tmp_path)


def test_is_admin(cfg):
    assert is_admin("root-admin", cfg)
    assert not is_admin("alice", cfg)


def test_limits_for_user_override_and_default(cfg):
    assert limits_for("alice", cfg) == "alice-limits"
    assert limits_for("carol", cfg) == "default-limits"


def test_resolve_mounts_allowlist_is_read_only(cfg):
    host = (cfg.jobs_root.parent / "datasets").resolve()
    assert resolve_mounts("alice", ["datasets:/data"], cfg) == [f"{host}:/data:ro"]
    assert resolve_mounts("alice", ["datasets:/data:ro"], cfg) == [f"{host}:/data:ro"]


def test_resolve_mounts_allowlist_rejects_rw(cfg):
    with pytest.raises(ValueError):
        resolve_mounts("alice", ["datasets:/data:rw"], cfg)


def test_bare_name_maps_to_users_folder_and_is_created(cfg):
    host = (cfg.jobs_root / "alice" / "out").resolve()
    assert not host.exists()
    assert resolve_mounts("alice", ["out:/out"], cfg) == [f"{host}:/out:rw"]
    assert host.is_dir()


def test_bare_name_reuses_existing_folder_and_accepts_ro(cfg):
    host = (cfg.jobs_root / "alice" / "out").resolve()
    host.mkdir()
    assert resolve_mounts("alice", ["out:/out:ro"], cfg) == [f"{host}:/out:ro"]


def test_bare_name_symlink_out_of_users_folder_is_rejected(cfg):
    (cfg.jobs_root / "alice" / "link").symlink_to(Path("/etc"))
    with pytest.raises(ValueError):
        resolve_mounts("alice", ["link:/x"], cfg)


def test_resolve_mounts_rejects_absolute_host_path(cfg):
    host = (cfg.jobs_root / "alice" / "out").resolve()
    with pytest.raises(ValueError, match="absolute host paths"):
        resolve_mounts("alice", [f"{host}:/out"], cfg)


def test_resolve_mounts_rejects_etc(cfg):
    with pytest.raises(ValueError):
        resolve_mounts("alice", ["/etc:/etc"], cfg)


def test_resolve_mounts_rejects_other_users_dir(cfg):
    other = (cfg.jobs_root / "bob").resolve()
    with pytest.raises(ValueError):
        resolve_mounts("alice", [f"{other}:/x"], cfg)


@pytest.mark.parametrize("name", ["../bob", "..", ".", "", "a/b"])
def test_resolve_mounts_rejects_traversal_in_bare_name(cfg, name):
    with pytest.raises(ValueError):
        resolve_mounts("alice", [f"{name}:/x"], cfg)


def test_resolve_mounts_rejects_traversal_in_absolute_path(cfg):
    escape = f"{cfg.jobs_root / 'alice'}/../bob"
    with pytest.raises(ValueError):
        resolve_mounts("alice", [f"{escape}:/x"], cfg)


@pytest.mark.parametrize("entry", ["datasets", "datasets:data", "datasets:/data:xx", "datasets:/a/../b"])
def test_resolve_mounts_rejects_bad_format(cfg, entry):
    with pytest.raises(ValueError):
        resolve_mounts("alice", [entry], cfg)


def test_username_for_uid_matches_passwd():
    assert username_for_uid(os.getuid()) == pwd.getpwuid(os.getuid()).pw_name


@pytest.mark.skipif(not hasattr(socket, "SO_PEERCRED"), reason="SO_PEERCRED is Linux only")
def test_peer_uid_is_own_uid():
    left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        assert peer_uid(left) == os.getuid()
    finally:
        left.close()
        right.close()


def test_job_log_path_is_in_owner_home(tmp_path, monkeypatch):
    home = tmp_path / "home" / "alice"
    home.mkdir(parents=True)
    monkeypatch.setattr(users, "user_home", lambda user: home)
    assert job_log_path("alice", 7) == home / "saig-job-7.log"


def test_job_log_path_fails_when_home_is_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(users, "user_home", lambda user: tmp_path / "nohome")
    with pytest.raises(ValueError, match=r"home folder .* is missing"):
        job_log_path("alice", 7)


def test_job_log_path_fails_when_account_is_unknown(monkeypatch):
    def no_account(user):
        raise KeyError(user)

    monkeypatch.setattr(users, "user_home", no_account)
    with pytest.raises(ValueError, match="no Linux account"):
        job_log_path("ghost", 7)


def test_chown_to_owner_sets_owner_uid(tmp_path):
    target = tmp_path / "file.log"
    target.write_text("x")
    chown_to_owner(target, pwd.getpwuid(os.getuid()).pw_name)
    assert os.stat(target).st_uid == os.getuid()
