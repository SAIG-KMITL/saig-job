from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from saig_job.web.auth import require_admin
from saig_job.web.deps import CSRF_CHECK, Daemon, get_daemon

# ============================
# Config
# ============================

ADMIN_DEPENDENCIES = [Depends(require_admin)]

# ============================
# HTTP handlers
# ============================

router = APIRouter(prefix="/admin", dependencies=ADMIN_DEPENDENCIES)


@router.get("/jobs")
async def all_jobs(daemon: Daemon = Depends(get_daemon)) -> dict[str, Any]:
    return await daemon.call("status", all=True, limit=None)


@router.post("/jobs/{job_id}/cancel", dependencies=CSRF_CHECK)
async def cancel_any_job(job_id: int, daemon: Daemon = Depends(get_daemon)) -> dict[str, Any]:
    return await daemon.call("cancel", id=job_id)
