from __future__ import annotations

import json
import os
import socket
from typing import Any

from saig_job.accounts.users import username_for_uid
from saig_job.cli.format import NO_JOBS_TEXT, one_line
from saig_job.core.config import Config

# ============================
# Config
# ============================

SOCKET_TIMEOUT_S = 30.0
NO_ERROR_TEXT = "saig-jobd returned an error with no message. Check its log: journalctl -u saig-jobd -n 20"

# ============================
# Types
# ============================


class CliError(Exception):
    pass

# ============================
# Helpers
# ============================


def current_user() -> str:
    return username_for_uid(os.getuid())

# ============================
# Client calls
# ============================


def send(cfg: Config, request: dict[str, Any]) -> dict[str, Any]:
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
            conn.settimeout(SOCKET_TIMEOUT_S)
            conn.connect(str(cfg.socket_path))
            conn.sendall(json.dumps(request).encode() + b"\n")
            with conn.makefile("rb") as reader:
                reply = reader.readline()
    except (FileNotFoundError, ConnectionRefusedError) as err:
        raise CliError(f"saig-jobd is not running (no socket at {cfg.socket_path}); start the daemon and try again") from err
    except OSError as err:
        raise CliError(f"saig-jobd did not answer on {cfg.socket_path}: {one_line(str(err))}") from err
    if not reply:
        raise CliError("saig-jobd closed the connection without answering. Check its log: journalctl -u saig-jobd -n 20")
    return json.loads(reply)


def checked(reply: dict[str, Any]) -> dict[str, Any]:
    if not reply.get("ok"):
        raise CliError(reply.get("error") or NO_ERROR_TEXT)
    return reply


def job_rows(cfg: Config, show_all: bool = False) -> list[dict[str, Any]]:
    return checked(send(cfg, {"op": "status", "all": show_all}))["jobs"]


def job_row(cfg: Config, job_id: int) -> dict[str, Any]:
    return next((row for row in job_rows(cfg) if row.get("id") == job_id), {})


def newest_job_id(cfg: Config) -> int:
    rows = job_rows(cfg)
    if not rows:
        raise CliError(NO_JOBS_TEXT)
    return max(row["id"] for row in rows)


def job_id_or_newest(cfg: Config, job_id: int | None) -> int:
    return newest_job_id(cfg) if job_id is None else job_id

def read_log_page(cfg: Config, job_id: int, offset: int) -> dict[str, Any]:
    return checked(send(cfg, {"op": "logs", "id": job_id, "offset": offset}))
