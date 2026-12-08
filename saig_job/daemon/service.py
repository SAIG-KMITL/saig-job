from __future__ import annotations

import json
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from saig_job.accounts.users import is_admin, job_log_path, limits_for, resolve_mounts, user_home
from saig_job.core.config import Config
from saig_job.core.log import get_logger
from saig_job.daemon.protocol import ACTIVE_STATUSES, DONE_STATUSES, NOTHING_TO_CANCEL, error, int_field, ok, summary, workdir
from saig_job.jobs.spec import SpecError, normalize_spec
from saig_job.jobs.store import Store
from saig_job.runtime.runner import Runner, RunHandle
from saig_job.scheduling.scheduler import Scheduler


# ============================
# Config
# ============================

LOG = get_logger("daemon")

TICK_INTERVAL_S = 1.0
STATUS_LIMIT = 5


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
        queued = self.store.list_jobs(user, ("queued",))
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
        jobs = self.store.list_jobs(owner)[-STATUS_LIMIT:]
        return ok(jobs=[summary(job) for job in jobs])

    def _queue(self, request: dict[str, Any], user: str) -> dict[str, Any]:
        jobs = self.store.list_jobs(None, ACTIVE_STATUSES)
        return ok(jobs=[summary(job) for job in jobs])

    def _gpu(self, request: dict[str, Any], user: str) -> dict[str, Any]:
        running = self.store.list_jobs(None, ("running",))
        queued = self.store.list_jobs(None, ("queued",))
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
        if status == "running":
            self.runner.kill(RunHandle(job_id=job_id, container_id=job.get("container_id"), pid=job.get("pid")))
        self.store.set_status(job_id, "cancelled", finished_at=self.clock())
        LOG.info("job %d cancelled by %s", job_id, user)
        return ok()

    def _owned_job(self, job_id: int, user: str) -> dict[str, Any]:
        job = self.store.get_job(job_id)
        if job is None or (job.get("owner") != user and not is_admin(user, self.cfg)):
            raise SpecError(f"There is no job {job_id}. See your jobs with: saig-job status")
        return job
