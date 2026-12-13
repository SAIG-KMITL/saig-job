from __future__ import annotations

import json
import threading
import time
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path
from typing import Any

from saig_job.accounts.users import is_admin, job_log_path, limits_for, resolve_mounts, user_home
from saig_job.core.config import Config
from saig_job.core.host import host_resources
from saig_job.core.log import get_logger
from saig_job.daemon.protocol import (
    NOTHING_TO_CANCEL,
    error,
    int_field,
    ok,
    summary,
    workdir,
)
from saig_job.jobs.spec import SpecError, normalize_spec
from saig_job.jobs.status import ACTIVE_STATUSES, CANCELLED, DONE_STATUSES, QUEUED, RUNNING
from saig_job.jobs.store import Store
from saig_job.runtime.runner import RunHandle, Runner
from saig_job.scheduling.scheduler import Scheduler

# ============================
# Config
# ============================

LOG = get_logger("daemon")

TICK_INTERVAL_S = 1.0
STATUS_LIMIT = 5
HISTORY_STEP_S = 60
HISTORY_WINDOW_S = 24 * 3600


# ============================
# Helpers
# ============================


def _count_owned(jobs: list[dict[str, Any]], user: str) -> int:
    return sum(1 for job in jobs if job.get("owner") == user)


def job_log(owner: str, job_id: int) -> Path:
    try:
        return job_log_path(owner, job_id)
    except ValueError as err:
        raise SpecError(str(err)) from err


def last_jobs(jobs: list[dict[str, Any]], limit: int | None) -> list[dict[str, Any]]:
    if limit is None:
        return jobs
    return jobs[max(0, len(jobs) - limit) :]


def history_times(since: int, now: float) -> list[float]:
    start = max(since, now - HISTORY_WINDOW_S)
    count = int((now - start) // HISTORY_STEP_S)
    return [start + step * HISTORY_STEP_S for step in range(count + 1)]


def committed_gb_at(jobs: list[dict[str, Any]], at: float, now: float) -> float:
    total = 0.0
    for job in jobs:
        started = job.get("started_at")
        if started is None:
            continue
        ended = job.get("finished_at") if job.get("finished_at") is not None else now
        if started <= at < ended:
            total += float(job["vram"])
    return total


def read_log(path: Path, offset: int) -> tuple[str, int]:
    if not path.exists():
        return "", offset
    with path.open("rb") as handle:
        handle.seek(offset)
        chunk = handle.read()
    return chunk.decode("utf-8", errors="replace"), offset + len(chunk)


def tick_forever(service: Service, interval_s: float, stop: threading.Event) -> None:
    while not stop.is_set():
        try:
            service.tick()
        except Exception:
            LOG.exception("scheduler tick failed")
        stop.wait(interval_s)


# ============================
# Main logic
# ============================


class Service:
    def __init__(
        self,
        cfg: Config,
        store: Store,
        runner: Runner,
        scheduler: Scheduler,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self.cfg = cfg
        self.store = store
        self.runner = runner
        self.scheduler = scheduler
        self.clock = clock
        self.lock = threading.Lock()
        self.ops: dict[str, Callable[[dict[str, Any], str], dict[str, Any]]] = {
            "submit": self._submit,
            "status": self._status,
            "queue": self._queue,
            "gpu": self._gpu,
            "logs": self._logs,
            "cancel": self._cancel,
            "check": self._check,
            "job": self._job,
            "gpu_history": self._gpu_history,
            "limits": self._limits,
        }

    def tick(self) -> None:
        with self.lock:
            self.scheduler.tick()

    def dispatch(self, line: bytes, user: str) -> dict[str, Any]:
        try:
            request = json.loads(line)
        except json.JSONDecodeError:
            return error("request is not valid JSON")
        op = request.get("op") if isinstance(request, dict) else None
        handler = self.ops.get(op) if isinstance(op, str) else None
        if handler is None:
            return error(f"unknown op {op!r}; use one of {', '.join(self.ops)}")
        try:
            with self.lock:
                return handler(request, user)
        except SpecError as err:
            return error(str(err))
        except Exception:
            LOG.exception("op %s failed for %s", op, user)
            return error("internal error; see the daemon log")

    def _submit(self, request: dict[str, Any], user: str) -> dict[str, Any]:
        spec = normalize_spec(request.get("spec"), user, self.cfg, workdir(request))
        limits = limits_for(user, self.cfg)
        queued = self.store.list_jobs(user, (QUEUED,))
        if len(queued) >= limits.max_queued:
            raise SpecError(
                f"You already have {len(queued)} jobs waiting. Your limit is {limits.max_queued}. "
                "Wait for some to finish, or cancel one with: saig-job cancel <id>"
            )
        job_id = self.store.add_job(user, spec)
        LOG.info("job %d queued for %s: %s", job_id, user, spec["name"])
        return ok(
            id=job_id,
            log_path=str(job_log(user, job_id)),
            workdir=spec["workdir"],
            home=str(user_home(user)),
            name=spec["name"],
            notebook=spec.get("notebook"),
            vram=spec["vram"],
            cpus=spec["cpus"],
            mem_gb=spec["mem_gb"],
            timeout_s=spec["timeout_s"],
            mounts=resolve_mounts(user, spec["mounts"], self.cfg),
        )

    def _check(self, request: dict[str, Any], user: str) -> dict[str, Any]:
        spec = normalize_spec(request.get("spec"), user, self.cfg, workdir(request))
        return ok(spec=spec)

    def _status(self, request: dict[str, Any], user: str) -> dict[str, Any]:
        owner = None if request.get("all") and is_admin(user, self.cfg) else user
        limit = self._status_limit(request)
        jobs = last_jobs(self.store.list_jobs(owner), limit)
        return ok(jobs=[summary(job) for job in jobs])

    def _status_limit(self, request: dict[str, Any]) -> int | None:
        if "limit" in request and request["limit"] is None:
            return None
        limit = int_field(request, "limit", STATUS_LIMIT)
        if limit < 0:
            raise SpecError("limit must be 0 or more")
        return limit

    def _job(self, request: dict[str, Any], user: str) -> dict[str, Any]:
        return ok(job=self._owned_job(int_field(request, "id"), user))

    def _gpu_history(self, request: dict[str, Any], user: str) -> dict[str, Any]:
        now = self.clock()
        jobs = self.store.list_jobs(None)
        points = [
            {"t": at, "used_gb": committed_gb_at(jobs, at, now)}
            for at in history_times(int_field(request, "since", 0), now)
        ]
        return ok(points=points)

    def _limits(self, request: dict[str, Any], user: str) -> dict[str, Any]:
        used = {
            "queued": len(self.store.list_jobs(user, (QUEUED,))),
            "running": len(self.store.list_jobs(user, (RUNNING,))),
        }
        defaults = self.cfg.defaults
        return ok(
            limits=asdict(limits_for(user, self.cfg)),
            used=used,
            defaults={"cpus": defaults.cpus, "mem_gb": defaults.mem_gb, "timeout_s": defaults.timeout_s},
            host=host_resources(),
        )

    def _queue(self, request: dict[str, Any], user: str) -> dict[str, Any]:
        jobs = self.store.list_jobs(None, ACTIVE_STATUSES)
        return ok(jobs=[summary(job) for job in jobs])

    def _gpu(self, request: dict[str, Any], user: str) -> dict[str, Any]:
        running = self.store.list_jobs(None, (RUNNING,))
        queued = self.store.list_jobs(None, (QUEUED,))
        jobs_gb = sum(float(job["vram"]) for job in running)
        card_gb = self.cfg.gpu_total_gb
        reserve_gb = self.cfg.gpu_reserve_gb
        return ok(
            card_gb=card_gb,
            reserve_gb=reserve_gb,
            jobs_gb=jobs_gb,
            free_gb=max(0.0, card_gb - reserve_gb - jobs_gb),
            running=len(running),
            queued=len(queued),
            my_running=_count_owned(running, user),
            my_queued=_count_owned(queued, user),
        )

    def _logs(self, request: dict[str, Any], user: str) -> dict[str, Any]:
        job_id = int_field(request, "id")
        job = self._owned_job(job_id, user)
        log = job_log(job["owner"], job_id)
        data, offset = read_log(log, int_field(request, "offset", 0))
        return ok(data=data, offset=offset, status=job.get("status"), log_path=str(log))

    def _cancel(self, request: dict[str, Any], user: str) -> dict[str, Any]:
        job_id = int_field(request, "id")
        job = self._owned_job(job_id, user)
        status = job.get("status")
        if status not in ACTIVE_STATUSES:
            raise SpecError(f"job {job_id} is already {status}{NOTHING_TO_CANCEL if status in DONE_STATUSES else ''}")
        if status == RUNNING:
            self.runner.kill(RunHandle(job_id=job_id, container_id=job.get("container_id"), pid=job.get("pid")))
        self.store.set_status(job_id, CANCELLED, finished_at=self.clock())
        LOG.info("job %d cancelled by %s", job_id, user)
        return ok()

    def _owned_job(self, job_id: int, user: str) -> dict[str, Any]:
        job = self.store.get_job(job_id)
        if job is None or (job.get("owner") != user and not is_admin(user, self.cfg)):
            raise SpecError(f"There is no job {job_id}. See your jobs with: saig-job status")
        return job
