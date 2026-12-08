from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from saig_job.accounts.users import job_log_path, limits_for, resolve_mounts
from saig_job.core.log import get_logger
from saig_job.scheduling.fairshare import pick_next
from saig_job.scheduling.watchdog import over_budget

if TYPE_CHECKING:
    from saig_job.core.config import Config
    from saig_job.gpu.gpu import GpuBackend, GpuState
    from saig_job.gpu.inference import InferenceController
    from saig_job.jobs.store import Store
    from saig_job.runtime.runner import RunHandle, Runner

# ============================
# Config
# ============================

QUEUED = "queued"
RUNNING = "running"
DONE = "done"
FAILED = "failed"
KILLED = "killed"
TIMEOUT = "timeout"

# ============================
# Types
# ============================


@dataclass(frozen=True)
class _Active:
    job: dict
    handle: RunHandle
    started_at: float


# ============================
# Main logic
# ============================


class Scheduler:
    def __init__(
        self,
        cfg: Config,
        store: Store,
        gpu: GpuBackend,
        inference: InferenceController,
        runner: Runner,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self._cfg = cfg
        self._store = store
        self._gpu = gpu
        self._inference = inference
        self._runner = runner
        self._clock = clock
        self._active: dict[int, _Active] = {}
        self._paused = False
        self._idle_since: float | None = None
        self._log = get_logger("scheduler")

    def tick(self) -> None:
        now = self._clock()
        gpu_state = self._gpu.read()
        self._reap(now)
        self._enforce_watchdog(gpu_state, now)
        self._start_jobs(now)
        self._manage_inference(now)

    def run_forever(self, interval_s: float = 1.0) -> None:
        while True:
            try:
                self.tick()
            except Exception:
                self._log.exception("scheduler tick failed")
            time.sleep(interval_s)

    def _reap(self, now: float) -> None:
        for active in list(self._active.values()):
            code = self._runner.poll(active.handle)
            if code is not None:
                self._finish(active, DONE if code == 0 else FAILED, now, exit_code=code)
            elif now - active.started_at > active.job["timeout_s"]:
                self._runner.kill(active.handle)
                self._finish(active, TIMEOUT, now, error="timeout reached")
        self._fail_orphans(now)

    def _fail_orphans(self, now: float) -> None:
        for job in self._store.list_jobs(None, (RUNNING,)):
            if job["id"] not in self._active:
                self._store.set_status(
                    job["id"], FAILED, finished_at=now, error="scheduler restarted while job was running"
                )

    def _enforce_watchdog(self, gpu_state: GpuState, now: float) -> None:
        pid_to_job = {a.handle.pid: a.job["id"] for a in self._active.values() if a.handle.pid is not None}
        for active in list(self._active.values()):
            if over_budget(active.job, gpu_state, pid_to_job, self._cfg.watchdog_factor):
                self._runner.kill(active.handle)
                self._finish(active, KILLED, now, error="used more GPU memory than vram")

    def _start_jobs(self, now: float) -> None:
        queued = self._store.list_jobs(None, (QUEUED,))
        usage = {owner: self._store.gpu_usage(owner) for owner in {job["owner"] for job in queued}}
        started_owners: set[str] = set()
        for job in pick_next(queued, usage, now, self._cfg.fairshare_halflife_s):
            owner = job["owner"]
            if owner in started_owners or not self._fits(job) or not self._under_max_running(owner):
                continue
            if self._start(job, now):
                started_owners.add(owner)

    def _start(self, job: dict, now: float) -> bool:
        try:
            mounts = resolve_mounts(job["owner"], job["mounts"], self._cfg)
            log_path = job_log_path(job["owner"], job["id"])
        except ValueError as exc:
            self._store.set_status(job["id"], FAILED, finished_at=now, error=str(exc))
            self._log.warning("job %s rejected: %s", job["id"], exc)
            return False
        self._pause_inference()
        workdir = Path(job["workdir"])
        try:
            handle = self._runner.start({**job, "log_path": str(log_path)}, workdir, mounts)
        except Exception as exc:
            self._store.set_status(job["id"], FAILED, finished_at=now, error=str(exc))
            self._log.exception("job %s failed to start", job["id"])
            return False
        self._active[job["id"]] = _Active(job, handle, now)
        self._store.set_status(job["id"], RUNNING, container_id=handle.container_id, started_at=now)
        self._log.info("job %s started owner=%s vram=%s", job["id"], job["owner"], job["vram"])
        return True

    def _pause_inference(self) -> None:
        if self._inference.is_running():
            self._inference.stop()
            self._paused = True
            self._log.info("inference paused for GPU jobs")

    def _manage_inference(self, now: float) -> None:
        busy = bool(self._active) or bool(self._store.list_jobs(None, (QUEUED,)))
        if busy:
            self._idle_since = None
            return
        if self._idle_since is None:
            self._idle_since = now
        if self._paused and now - self._idle_since >= self._cfg.idle_grace_s:
            self._inference.start()
            self._paused = False
            self._log.info("inference restarted after idle grace")

    def _finish(self, active: _Active, status: str, now: float, **fields: object) -> None:
        job = active.job
        del self._active[job["id"]]
        self._store.set_status(job["id"], status, finished_at=now, **fields)
        self._store.add_gpu_seconds(job["owner"], now - active.started_at, now)
        self._log.info("job %s %s owner=%s", job["id"], status, job["owner"])

    def _fits(self, job: dict) -> bool:
        committed = sum(a.job["vram"] for a in self._active.values())
        return job["vram"] <= self._cfg.gpu_total_gb - self._cfg.gpu_reserve_gb - committed

    def _under_max_running(self, owner: str) -> bool:
        running = sum(1 for a in self._active.values() if a.job["owner"] == owner)
        return running < limits_for(owner, self._cfg).max_running
