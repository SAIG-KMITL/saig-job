from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query

from saig_job.web.deps import Daemon, get_daemon

# ============================
# HTTP handlers
# ============================

router = APIRouter()


@router.get("/gpu")
async def gpu(daemon: Daemon = Depends(get_daemon)) -> dict[str, Any]:
    return await daemon.call("gpu")


@router.get("/gpu/history")
async def gpu_history(
    since: int = Query(0, ge=0),
    daemon: Daemon = Depends(get_daemon),
) -> dict[str, Any]:
    return await daemon.call("gpu_history", since=since)
