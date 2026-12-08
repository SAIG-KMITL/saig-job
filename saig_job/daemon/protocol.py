from __future__ import annotations

from typing import Any

from saig_job.jobs.spec import SpecError


# ============================
# Config
# ============================

ACTIVE_STATUSES = ("queued", "running")
DONE_STATUSES = ("done", "failed", "cancelled")
NOTHING_TO_CANCEL = ". Nothing to cancel."
TERMINAL_STATUSES = ("done", "failed", "cancelled", "killed", "timeout")
SUMMARY_KEYS = ("id", "owner", "name", "status", "vram", "exit_code", "started_at", "finished_at")


# ============================
# Helpers
# ============================


def ok(**fields: Any) -> dict[str, Any]:
    return {"ok": True, **fields}


def error(message: str) -> dict[str, Any]:
    return {"ok": False, "error": message}


def int_field(request: dict[str, Any], key: str, default: int | None = None) -> int:
    try:
        return int(request.get(key, default))
    except (TypeError, ValueError) as err:
        raise SpecError(f"{key} must be a number") from err


def workdir(request: dict[str, Any]) -> str:
    workdir = request.get("workdir")
    if not isinstance(workdir, str) or not workdir:
        raise SpecError("Run saig-job from inside your job folder.")
    return workdir


def summary(job: dict[str, Any]) -> dict[str, Any]:
    return {key: job.get(key) for key in SUMMARY_KEYS}
