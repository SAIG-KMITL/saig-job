from __future__ import annotations

import argparse
import json
import os
import re
import socketserver
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from saig_job.core.config import Config, format_duration, load_config, parse_duration
from saig_job.gpu.gpu import make_gpu_backend
from saig_job.gpu.inference import make_inference_controller
from saig_job.core.log import get_logger
from saig_job.jobs.notebook import NOTEBOOK_SUFFIX, notebook_command
from saig_job.runtime.runner import Runner, RunHandle, make_runner
from saig_job.scheduling.scheduler import Scheduler
from saig_job.jobs.store import Store
from saig_job.accounts.users import (
    is_admin,
    job_log_path,
    limits_for,
    peer_uid,
    resolve_mounts,
    user_home,
    user_job_root,
    username_for_uid,
)

# ============================
# Config
# ============================

LOG = get_logger("daemon")

CONFIG_ENV = "SAIG_JOB_CONFIG"
USER_CONFIG = Path.home() / ".config" / "saig-job" / "config.yaml"
SYSTEM_CONFIG = Path("/etc/saig-job/config.yaml")
DB_NAME = "saig-job.db"
SOCKET_MODE = 0o666
TICK_INTERVAL_S = 1.0
STATUS_LIMIT = 5

NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,62}")

ACTIVE_STATUSES = ("queued", "running")
DONE_STATUSES = ("done", "failed", "cancelled")
NOTHING_TO_CANCEL = ". Nothing to cancel."
TERMINAL_STATUSES = ("done", "failed", "cancelled", "killed", "timeout")
SUMMARY_KEYS = ("id", "owner", "name", "status", "vram", "exit_code", "started_at", "finished_at")
SPEC_KEYS = frozenset({"name", "command", "notebook", "vram", "cpus", "mem", "timeout", "mounts", "env"})
IMAGE_KEY = "image"
IMAGE_ERROR = "image is set by the admin in the config; remove the image line"
FAKE_SPEC_KEYS = frozenset({"fake_duration_s"})

# ============================
# Types
# ============================


class SpecError(ValueError):
    pass


# ============================
# Helpers
# ============================


def config_path(arg: Path | None) -> Path:
    if arg is not None:
        return arg
    if os.environ.get(CONFIG_ENV):
        return Path(os.environ[CONFIG_ENV])
    # Non-login shells (ssh host cmd, cron) skip /etc/profile.d, so fall back to the installed config
    return USER_CONFIG if USER_CONFIG.exists() else SYSTEM_CONFIG


def fmt(value: float) -> str:
    return f"{value:g}"


def _number(value: Any, key: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as err:
        raise SpecError(f"{key} must be a number, got {value!r}") from err
    if number <= 0:
        raise SpecError(f"{key} must be above 0, got {fmt(number)}")
    return number


def _name(raw: dict[str, Any], workdir: str) -> str:
    name = str(raw.get("name") or Path(workdir).name)
    if NAME_RE.fullmatch(name) is None:
        raise SpecError(f"name {name!r} may use letters, digits, '.', '_' and '-', and must start with a letter or digit")
    return name


def _command(raw: dict[str, Any]) -> str:
    command = raw.get("command")
    if not isinstance(command, str) or not command.strip():
        raise SpecError("command is required, for example command: python train.py")
    return command


def _notebook(raw: dict[str, Any], workdir: Path) -> str:
    value = raw["notebook"]
    if not isinstance(value, str) or not value.endswith(NOTEBOOK_SUFFIX):
        raise SpecError("notebook must be a .ipynb file, for example notebook: train.ipynb")
    path = Path(value)
    if path.is_absolute() or ".." in path.parts:
        raise SpecError("notebook must be a path inside this folder, like train.ipynb or nb/train.ipynb")
    if not (workdir / path).is_file():
        raise SpecError(f"notebook {value} not found in {workdir}")
    return value


def _run_target(raw: dict[str, Any], workdir: Path) -> dict[str, Any]:
    has_command = raw.get("command") is not None
    has_notebook = raw.get("notebook") is not None
    if has_command and has_notebook:
        raise SpecError("set command or notebook, not both")
    if has_notebook:
        path = _notebook(raw, workdir)
        return {"notebook": path, "command": notebook_command(path)}
    if not has_command:
        raise SpecError("set command or notebook, for example notebook: train.ipynb")
    return {"command": _command(raw)}


def _vram(raw: dict[str, Any], user: str, cfg: Config) -> float:
    if "vram" not in raw:
        raise SpecError("vram is required, in GB, for example vram: 12")
    vram = _number(raw["vram"], "vram")
    card_gb = cfg.gpu_total_gb - cfg.gpu_reserve_gb
    if vram > card_gb:
        raise SpecError(f"vram {fmt(vram)} is above the {fmt(cfg.gpu_total_gb)} GB card; use {fmt(card_gb)} or less")
    user_gb = limits_for(user, cfg).max_vram_gb
    if vram > user_gb:
        raise SpecError(f"vram {fmt(vram)} is above your limit of {fmt(user_gb)} GB; use {fmt(user_gb)} or less")
    return vram


def _timeout(raw: dict[str, Any], user: str, cfg: Config) -> int:
    try:
        seconds = parse_duration(raw.get("timeout", cfg.defaults.timeout_s))
    except ValueError as err:
        raise SpecError(str(err)) from err
    max_s = limits_for(user, cfg).max_timeout_s
    if seconds > max_s:
        limit = format_duration(max_s)
        raise SpecError(f"timeout {format_duration(seconds)} is above your limit of {limit}; use {limit} or less")
    return seconds


def _mounts(raw: dict[str, Any], user: str, cfg: Config) -> list[str]:
    mounts = raw.get("mounts", [])
    if not isinstance(mounts, list) or not all(isinstance(item, str) for item in mounts):
        raise SpecError('mounts must be a list of text entries, like ["datasets:/data:ro"]')
    try:
        resolve_mounts(user, mounts, cfg)
    except ValueError as err:
        raise SpecError(str(err)) from err
    return mounts


def _env(raw: dict[str, Any]) -> dict[str, str]:
    env = raw.get("env", {})
    if not isinstance(env, dict):
        raise SpecError("env must be a mapping, like env: {WANDB_MODE: offline}")
    return {str(key): str(value) for key, value in env.items()}


def _allowed_keys(cfg: Config) -> frozenset[str]:
    if cfg.runner_backend == "fake":
        return SPEC_KEYS | FAKE_SPEC_KEYS
    return SPEC_KEYS


def normalize_spec(raw: Any, user: str, cfg: Config, workdir: str) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise SpecError("the job must be a set of fields, like command: and vram:")
    if IMAGE_KEY in raw:
        raise SpecError(IMAGE_ERROR)
    allowed = _allowed_keys(cfg)
    unknown = sorted(set(raw) - allowed)
    if unknown:
        raise SpecError(f"unknown field {', '.join(unknown)}; allowed fields are {', '.join(sorted(allowed))}")
    checked_workdir = _checked_workdir(workdir, user, cfg)
    spec: dict[str, Any] = {
        "name": _name(raw, workdir),
        **_run_target(raw, Path(checked_workdir)),
        "vram": _vram(raw, user, cfg),
        "cpus": _number(raw.get("cpus", cfg.defaults.cpus), "cpus"),
        "mem_gb": _number(raw.get("mem", cfg.defaults.mem_gb), "mem"),
        "timeout_s": _timeout(raw, user, cfg),
        "mounts": _mounts(raw, user, cfg),
        "env": _env(raw),
        "workdir": checked_workdir,
    }
    if "fake_duration_s" in raw:
        spec["fake_duration_s"] = _number(raw["fake_duration_s"], "fake_duration_s")
    return spec


def _ok(**fields: Any) -> dict[str, Any]:
    return {"ok": True, **fields}


def _error(message: str) -> dict[str, Any]:
    return {"ok": False, "error": message}


def _int_field(request: dict[str, Any], key: str, default: int | None = None) -> int:
    try:
        return int(request.get(key, default))
    except (TypeError, ValueError) as err:
        raise SpecError(f"{key} must be a number") from err


def _workdir(request: dict[str, Any]) -> str:
    workdir = request.get("workdir")
    if not isinstance(workdir, str) or not workdir:
        raise SpecError("Run saig-job from inside your job folder.")
    return workdir


def _checked_workdir(workdir: str, user: str, cfg: Config) -> str:
    path = Path(workdir).resolve()
    if not path.is_dir():
        raise SpecError(f"workdir is not a folder: {workdir}")
    allowed = (user_home(user), user_job_root(user, cfg))
    if not any(path.is_relative_to(root) for root in allowed):
        raise SpecError("workdir must be inside your home folder or your saig-job folder")
    return str(path)


def _summary(job: dict[str, Any]) -> dict[str, Any]:
    return {key: job.get(key) for key in SUMMARY_KEYS}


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


def _tick_forever(service: Service, interval_s: float, stop: threading.Event) -> None:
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
            return _error("request is not valid JSON")
        op = request.get("op") if isinstance(request, dict) else None
        handler = self.ops.get(op) if isinstance(op, str) else None
        if handler is None:
            return _error(f"unknown op {op!r}; use one of {', '.join(self.ops)}")
        try:
            with self.lock:
                return handler(request, user)
        except SpecError as err:
            return _error(str(err))
        except Exception:
            LOG.exception("op %s failed for %s", op, user)
            return _error("internal error; see the daemon log")

    def _submit(self, request: dict[str, Any], user: str) -> dict[str, Any]:
        spec = normalize_spec(request.get("spec"), user, self.cfg, _workdir(request))
        limits = limits_for(user, self.cfg)
        queued = self.store.list_jobs(user, ("queued",))
        if len(queued) >= limits.max_queued:
            raise SpecError(
                f"You already have {len(queued)} jobs waiting. Your limit is {limits.max_queued}. "
                "Wait for some to finish, or cancel one with: saig-job cancel <id>"
            )
        job_id = self.store.add_job(user, spec)
        LOG.info("job %d queued for %s: %s", job_id, user, spec["name"])
        return _ok(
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
        spec = normalize_spec(request.get("spec"), user, self.cfg, _workdir(request))
        return _ok(spec=spec)

    def _status(self, request: dict[str, Any], user: str) -> dict[str, Any]:
        owner = None if request.get("all") and is_admin(user, self.cfg) else user
        jobs = self.store.list_jobs(owner)[-STATUS_LIMIT:]
        return _ok(jobs=[_summary(job) for job in jobs])

    def _queue(self, request: dict[str, Any], user: str) -> dict[str, Any]:
        jobs = self.store.list_jobs(None, ACTIVE_STATUSES)
        return _ok(jobs=[_summary(job) for job in jobs])

    def _gpu(self, request: dict[str, Any], user: str) -> dict[str, Any]:
        running = self.store.list_jobs(None, ("running",))
        queued = self.store.list_jobs(None, ("queued",))
        jobs_gb = sum(float(job["vram"]) for job in running)
        card_gb = self.cfg.gpu_total_gb
        reserve_gb = self.cfg.gpu_reserve_gb
        return _ok(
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
        job_id = _int_field(request, "id")
        job = self._owned_job(job_id, user)
        log = job_log(job["owner"], job_id)
        data, offset = read_log(log, _int_field(request, "offset", 0))
        return _ok(data=data, offset=offset, status=job.get("status"), log_path=str(log))

    def _cancel(self, request: dict[str, Any], user: str) -> dict[str, Any]:
        job_id = _int_field(request, "id")
        job = self._owned_job(job_id, user)
        status = job.get("status")
        if status not in ACTIVE_STATUSES:
            raise SpecError(f"job {job_id} is already {status}{NOTHING_TO_CANCEL if status in DONE_STATUSES else ''}")
        if status == "running":
            self.runner.kill(RunHandle(job_id=job_id, container_id=job.get("container_id"), pid=job.get("pid")))
        self.store.set_status(job_id, "cancelled", finished_at=self.clock())
        LOG.info("job %d cancelled by %s", job_id, user)
        return _ok()

    def _owned_job(self, job_id: int, user: str) -> dict[str, Any]:
        job = self.store.get_job(job_id)
        if job is None or (job.get("owner") != user and not is_admin(user, self.cfg)):
            raise SpecError(f"There is no job {job_id}. See your jobs with: saig-job status")
        return job


class RequestHandler(socketserver.StreamRequestHandler):
    def handle(self) -> None:
        try:
            user = username_for_uid(peer_uid(self.request))
        except KeyError:
            reply = _error("your user id has no Linux account")
        else:
            reply = self.server.service.dispatch(self.rfile.readline(), user)
        self.wfile.write(json.dumps(reply).encode() + b"\n")


class SaigJobServer(socketserver.ThreadingUnixStreamServer):
    daemon_threads = True

    def __init__(self, socket_path: Path, service: Service) -> None:
        self.service = service
        super().__init__(str(socket_path), RequestHandler)

    def server_bind(self) -> None:
        super().server_bind()
        os.chmod(self.server_address, SOCKET_MODE)


def build_service(cfg: Config) -> Service:
    store = Store(cfg.state_dir / DB_NAME)
    runner = make_runner(cfg)
    scheduler = Scheduler(cfg, store, make_gpu_backend(cfg), make_inference_controller(cfg), runner)
    return Service(cfg, store, runner, scheduler)


def serve(cfg: Config, interval_s: float = TICK_INTERVAL_S) -> None:
    cfg.state_dir.mkdir(parents=True, exist_ok=True)
    cfg.socket_path.parent.mkdir(parents=True, exist_ok=True)
    cfg.socket_path.unlink(missing_ok=True)
    service = build_service(cfg)
    server = SaigJobServer(cfg.socket_path, service)
    stop = threading.Event()
    threading.Thread(target=_tick_forever, args=(service, interval_s, stop), name="scheduler", daemon=True).start()
    LOG.info("listening on %s", cfg.socket_path)
    try:
        server.serve_forever()
    finally:
        stop.set()
        server.server_close()
        cfg.socket_path.unlink(missing_ok=True)


# ============================
# Entry point
# ============================


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="saig-jobd", description="Run the saig-job daemon.")
    parser.add_argument("--config", type=Path, default=None, help="config file (default: $SAIG_JOB_CONFIG or ~/.config/saig-job/config.yaml)")
    args = parser.parse_args(argv)
    serve(load_config(config_path(args.config)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
