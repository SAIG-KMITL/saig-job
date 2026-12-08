from __future__ import annotations

import os
import pwd
from dataclasses import dataclass

# ============================
# Config
# ============================

ROOT_UID = 0
FORBIDDEN_TEXT = "privilege drop left root reachable"
MISMATCH_TEXT = "privilege drop mismatch: uid {uid} gid {gid}, want uid {want_uid} gid {want_gid}"

# ============================
# Types
# ============================


@dataclass(frozen=True)
class Identity:
    name: str
    uid: int
    gid: int
    groups: tuple[int, ...]
    home: str
    shell: str


# ============================
# Main logic
# ============================


def identity_for(pw: pwd.struct_passwd) -> Identity:
    groups = tuple(os.getgrouplist(pw.pw_name, pw.pw_gid))
    return Identity(pw.pw_name, pw.pw_uid, pw.pw_gid, groups, pw.pw_dir, pw.pw_shell)


def assert_dropped(uid: int, gid: int) -> None:
    if os.getuid() != uid or os.geteuid() != uid or os.getgid() != gid:
        raise RuntimeError(MISMATCH_TEXT.format(uid=os.getuid(), gid=os.getgid(), want_uid=uid, want_gid=gid))
    if uid != ROOT_UID and _can_become_root():
        raise RuntimeError(FORBIDDEN_TEXT)


def _can_become_root() -> bool:
    try:
        os.setuid(ROOT_UID)
    except PermissionError:
        return False
    return True


def drop_to(identity: Identity) -> None:
    os.setgroups(identity.groups)
    os.setgid(identity.gid)
    os.setuid(identity.uid)
    assert_dropped(identity.uid, identity.gid)
