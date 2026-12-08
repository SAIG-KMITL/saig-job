from __future__ import annotations

import pwd

import pam as pam_lib

# ============================
# State
# ============================

_backend = pam_lib.pam()

# ============================
# Main logic
# ============================


def passwd_entry(username: str) -> pwd.struct_passwd | None:
    try:
        return pwd.getpwnam(username)
    except KeyError:
        return None


def authenticate(username: str, password: str, service: str) -> bool:
    if not password or passwd_entry(username) is None:
        return False
    return bool(_backend.authenticate(username, password, service=service))
