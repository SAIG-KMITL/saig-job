from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from saig_job.jobs.templates import JOB_TEMPLATE
from saig_job.web.deps import CSRF_CHECK, Daemon, get_daemon

# ============================
# Config
# ============================

SEARCH_KEYS = ("id", "name", "owner")

# ============================
# Types
# ============================


class JobBody(BaseModel):
    spec: dict[str, Any]
    workdir: str


# ============================
# Helpers
# ============================


def search_text(job: dict[str, Any]) -> str:
    return " ".join(str(job[key]) for key in SEARCH_KEYS if job.get(key) is not None).lower()


def matches(job: dict[str, Any], status: str | None, query: str | None) -> bool:
    return (not status or job.get("status") == status) and (not query or query.lower() in search_text(job))


def filter_jobs(jobs: list[dict[str, Any]], status: str | None, query: str | None) -> list[dict[str, Any]]:
    return [job for job in jobs if matches(job, status, query)]


# ============================
# HTTP handlers
# ============================

router = APIRouter()


@router.get("/jobs")
async def list_jobs(
    daemon: Daemon = Depends(get_daemon),
    show_all: bool = Query(False, alias="all"),
    status: str | None = None,
    q: str | None = None,
) -> dict[str, Any]:
    reply = await daemon.call("status", all=show_all, limit=None)
    return {"jobs": filter_jobs(reply["jobs"], status, q)}


@router.get("/queue")
async def queue(daemon: Daemon = Depends(get_daemon)) -> dict[str, Any]:
    return await daemon.call("queue")


@router.get("/jobs/{job_id}")
async def get_job(job_id: int, daemon: Daemon = Depends(get_daemon)) -> dict[str, Any]:
    return await daemon.call("job", id=job_id)


@router.post("/jobs", dependencies=CSRF_CHECK)
async def submit_job(body: JobBody, daemon: Daemon = Depends(get_daemon)) -> dict[str, Any]:
    reply = await daemon.call("submit", spec=body.spec, workdir=body.workdir)
    return {"job_id": reply["id"], **reply}


@router.post("/jobs/check", dependencies=CSRF_CHECK)
async def check_job(body: JobBody, daemon: Daemon = Depends(get_daemon)) -> dict[str, Any]:
    return await daemon.call("check", spec=body.spec, workdir=body.workdir)


@router.post("/jobs/{job_id}/cancel", dependencies=CSRF_CHECK)
async def cancel_job(job_id: int, daemon: Daemon = Depends(get_daemon)) -> dict[str, Any]:
    return await daemon.call("cancel", id=job_id)


@router.get("/jobs/{job_id}/logs")
async def job_logs(
    job_id: int,
    offset: int = Query(0, ge=0),
    daemon: Daemon = Depends(get_daemon),
) -> dict[str, Any]:
    reply = await daemon.call("logs", id=job_id, offset=offset)
    return {"text": reply["data"], "offset": reply["offset"]}


@router.get("/limits")
async def limits(daemon: Daemon = Depends(get_daemon)) -> dict[str, Any]:
    return await daemon.call("limits")


@router.get("/templates")
async def templates() -> dict[str, str]:
    return {"job_yaml": JOB_TEMPLATE}
