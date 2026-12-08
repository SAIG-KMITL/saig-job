import shlex
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import IO, TYPE_CHECKING, Protocol

from saig_job.accounts.users import chown_to_owner, owner_ids, user_home
from saig_job.core.log import get_logger

if TYPE_CHECKING:
    from saig_job.core.config import Config, JobDefaults

# ============================
# Config
# ============================

DOCKER = "docker"
DOCKER_TIMEOUT_S = 120.0
IMAGE_PULL_TIMEOUT_S = 1800.0
GPU_DEVICE = "device=0"
CONTAINER_PREFIX = "saigjob-"
WORKDIR_TARGET = "/work"
FAKE_DEFAULT_DURATION_S = 1.0
FAKE_LOG_TEXT = (
    "[fake runner] would run: {command}\n[fake runner] in {workdir}, no GPU or Docker, done after {duration:g} s\n"
)
KILLED_EXIT_CODE = -9
LOG = get_logger("runner")

# ============================
# Types
# ============================


@dataclass
class RunHandle:
    job_id: int
    container_id: str | None
    pid: int | None


class Runner(Protocol):
    def start(self, job: dict, workdir: Path, mounts: list[str]) -> RunHandle: ...
    def poll(self, handle: RunHandle) -> int | None: ...
    def kill(self, handle: RunHandle) -> None: ...


@dataclass
class _FakeRun:
    started: float
    duration: float
    killed: bool = False


# ============================
# Helpers
# ============================


def container_name(job_id: int) -> str:
    return f"{CONTAINER_PREFIX}{job_id}"


def _argv(command: str | list[str]) -> list[str]:
    return shlex.split(command) if isinstance(command, str) else list(command)


def _open_job_log(path: Path, owner: str) -> IO[bytes]:
    log = path.open("ab")
    try:
        chown_to_owner(path, owner)
    except OSError:
        log.close()
        raise
    return log


def build_run_command(
    job: dict,
    workdir: Path,
    mounts: list[str],
    defaults: "JobDefaults",
    name: str,
) -> list[str]:
    cpus = job.get("cpus") or defaults.cpus
    mem_gb = job.get("mem") or defaults.mem_gb
    owner = job["owner"]
    uid, gid = owner_ids(owner)
    home = user_home(owner)
    cmd = [
        DOCKER,
        "run",
        "--rm",
        "--gpus",
        GPU_DEVICE,
        "--cpus",
        f"{cpus:g}",
        "--memory",
        f"{mem_gb:g}g",
        "--name",
        name,
        "--user",
        f"{uid}:{gid}",
        "-v",
        f"{workdir}:{WORKDIR_TARGET}",
        "-w",
        WORKDIR_TARGET,
        "-v",
        f"{home}:{home}",
        "-e",
        f"HOME={home}",
    ]
    for mount in mounts:
        cmd += ["-v", mount]
    for key, value in (job.get("env") or {}).items():
        cmd += ["-e", f"{key}={value}"]
    cmd.append(defaults.image)
    cmd += _argv(job["command"])
    return cmd


# ============================
# Main logic
# ============================


class DockerRunner:
    def __init__(self, defaults: "JobDefaults", popen=subprocess.Popen, run=subprocess.run):
        self._defaults = defaults
        self._popen = popen
        self._run = run
        self._procs: dict[int, subprocess.Popen] = {}
        self._logs: dict[int, IO[bytes]] = {}

    def start(self, job: dict, workdir: Path, mounts: list[str]) -> RunHandle:
        job_id = job["id"]
        name = container_name(job_id)
        self._ensure_image(self._defaults.image)
        cmd = build_run_command(job, workdir, mounts, self._defaults, name)
        log = _open_job_log(Path(job["log_path"]), job["owner"])
        try:
            proc = self._popen(cmd, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
        except Exception:
            log.close()
            raise
        self._procs[job_id] = proc
        self._logs[job_id] = log
        LOG.info("started job %s as %s", job_id, name)
        return RunHandle(job_id=job_id, container_id=name, pid=proc.pid)

    def poll(self, handle: RunHandle) -> int | None:
        code = self._procs[handle.job_id].poll()
        if code is not None:
            self._close_log(handle.job_id)
        return code

    def kill(self, handle: RunHandle) -> None:
        LOG.info("killing %s", handle.container_id)
        self._run(
            [DOCKER, "kill", handle.container_id],
            capture_output=True,
            timeout=DOCKER_TIMEOUT_S,
            check=False,
        )

    def _ensure_image(self, image: str) -> None:
        inspect = self._run(
            [DOCKER, "image", "inspect", image],
            capture_output=True,
            text=True,
            timeout=DOCKER_TIMEOUT_S,
            check=False,
        )
        if inspect.returncode == 0:
            return
        pull = self._run(
            [DOCKER, "pull", "-q", image],
            capture_output=True,
            text=True,
            timeout=IMAGE_PULL_TIMEOUT_S,
            check=False,
        )
        if pull.returncode != 0:
            detail = (pull.stderr or pull.stdout or "").strip()
            raise RuntimeError(f"cannot pull image {image}: {detail}")

    def _close_log(self, job_id: int) -> None:
        log = self._logs.pop(job_id, None)
        if log is not None:
            log.close()


# Local testing has no real output, so leave a note in the log to show the pipeline works.
def _write_fake_log(job: dict, workdir: Path, duration: float) -> None:
    if not job.get("log_path"):
        return
    text = FAKE_LOG_TEXT.format(command=job.get("command", ""), workdir=workdir, duration=duration)
    with _open_job_log(Path(job["log_path"]), job["owner"]) as log:
        log.write(text.encode())


class FakeRunner:
    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self._runs: dict[int, _FakeRun] = {}

    def start(self, job: dict, workdir: Path, mounts: list[str]) -> RunHandle:
        job_id = job["id"]
        duration = float(job.get("fake_duration_s", FAKE_DEFAULT_DURATION_S))
        _write_fake_log(job, workdir, duration)
        self._runs[job_id] = _FakeRun(started=self._clock(), duration=duration)
        return RunHandle(job_id=job_id, container_id=None, pid=job_id)

    def poll(self, handle: RunHandle) -> int | None:
        run = self._runs[handle.job_id]
        if run.killed:
            return KILLED_EXIT_CODE
        if self._clock() - run.started < run.duration:
            return None
        return 0

    def kill(self, handle: RunHandle) -> None:
        self._runs[handle.job_id].killed = True


def make_runner(cfg: "Config") -> Runner:
    if cfg.runner_backend == "docker":
        return DockerRunner(cfg.defaults)
    if cfg.runner_backend == "fake":
        return FakeRunner()
    raise ValueError(f"unknown runner_backend: {cfg.runner_backend}")
