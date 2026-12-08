import os
import pwd
import socket
import struct
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from saig_job.core.config import Config, UserLimits

# ============================
# Config
# ============================

RO = "ro"
RW = "rw"
MOUNT_MODES = (RO, RW)
UCRED_FORMAT = "3i"
LOG_NAME_FORMAT = "saig-job-{job_id}.log"

# ============================
# Helpers
# ============================


def _ensure_folder(host: Path, user_root: Path) -> None:
    if host.exists():
        return
    try:
        host.mkdir()
        owner = user_root.stat()
        os.chown(host, owner.st_uid, owner.st_gid)
    except OSError as err:
        raise ValueError(f"cannot create mount folder {host}: {err}") from err


def _resolve_mount(entry: str, user_root: Path, allowlist: dict[str, str]) -> str:
    parts = entry.split(":")
    if len(parts) not in (2, 3):
        raise ValueError(f"mount must be source:target[:ro|rw]: {entry}")
    source, target = parts[0], parts[1]
    mode = parts[2] if len(parts) == 3 else None
    if mode is not None and mode not in MOUNT_MODES:
        raise ValueError(f"mount mode must be ro or rw: {entry}")
    if not target.startswith("/") or ".." in PurePosixPath(target).parts:
        raise ValueError(f"mount target must be an absolute path without '..': {entry}")

    if source in allowlist:
        if mode == RW:
            raise ValueError(f"shared mount '{source}' is read-only")
        return f"{Path(allowlist[source]).resolve()}:{target}:{RO}"

    if Path(source).is_absolute():
        raise ValueError(f"absolute host paths are not allowed; use a folder name like out:/out: {entry}")
    if len(PurePosixPath(source).parts) != 1:
        raise ValueError(f"mount name must be one folder name inside your job folder: {source}")
    host = (user_root / source).resolve()
    if host == user_root or not host.is_relative_to(user_root):
        raise ValueError(f"mount name must be a folder inside your job folder: {source}")
    _ensure_folder(host, user_root)
    return f"{host}:{target}:{mode or RW}"


# ============================
# Main logic
# ============================


def user_home(user: str) -> Path:
    return Path(pwd.getpwnam(user).pw_dir).resolve()


def user_job_root(user: str, cfg: "Config") -> Path:
    return (cfg.jobs_root / user).resolve()


def job_log_path(owner: str, job_id: int) -> Path:
    try:
        home = user_home(owner)
    except KeyError as err:
        raise ValueError(f"{owner} has no Linux account, so job {job_id} has no log folder") from err
    if not home.is_dir():
        raise ValueError(f"home folder {home} of {owner} is missing; create it so job {job_id} can write its log")
    return home / LOG_NAME_FORMAT.format(job_id=job_id)


def owner_ids(owner: str) -> tuple[int, int]:
    account = pwd.getpwnam(owner)
    return account.pw_uid, account.pw_gid


def chown_to_owner(path: Path, owner: str) -> None:
    os.chown(path, *owner_ids(owner))


def peer_uid(conn: socket.socket) -> int:
    raw = conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize(UCRED_FORMAT))
    _, uid, _ = struct.unpack(UCRED_FORMAT, raw)
    return uid


def username_for_uid(uid: int) -> str:
    return pwd.getpwuid(uid).pw_name


def is_admin(user: str, cfg: "Config") -> bool:
    return user in cfg.admins


def limits_for(user: str, cfg: "Config") -> "UserLimits":
    return cfg.users.get(user, cfg.default_limits)


def resolve_mounts(user: str, mounts: list[str], cfg: "Config") -> list[str]:
    root = user_job_root(user, cfg)
    return [_resolve_mount(entry, root, cfg.mount_allowlist) for entry in mounts]
