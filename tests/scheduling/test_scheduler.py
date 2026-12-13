from pathlib import Path
from types import SimpleNamespace

import pytest

import saig_job.accounts.users as users
from saig_job.gpu.gpu import GpuState
from saig_job.jobs.status import DONE, FAILED, KILLED, QUEUED, RUNNING, TIMEOUT
from saig_job.jobs.store import Store
from saig_job.runtime.runner import RunHandle
from saig_job.scheduling.scheduler import Scheduler

T0 = 1_000_000.0
PID_BASE = 1000
GPU_TOTAL_GB = 10.0
GPU_RESERVE_GB = 1.0
SMALL = 4.0
BIG = 8.0


class FakeClock:
    def __init__(self, now: float) -> None:
        self.now = now

    def __call__(self) -> float:
        return self.now


class FakeGpu:
    def __init__(self) -> None:
        self.pids: dict[int, float] = {}

    def read(self) -> GpuState:
        return GpuState(total_gb=GPU_TOTAL_GB, used_gb=sum(self.pids.values()), pids=dict(self.pids))


class FakeInference:
    def __init__(self, running: bool) -> None:
        self.running = running
        self.stops = 0
        self.starts = 0

    def stop(self) -> None:
        self.running = False
        self.stops += 1

    def start(self) -> None:
        self.running = True
        self.starts += 1

    def is_healthy(self) -> bool:
        return self.running

    def is_running(self) -> bool:
        return self.running


class FakeRunner:
    def __init__(self, clock: FakeClock) -> None:
        self.clock = clock
        self.started: list[str] = []
        self.workdirs: dict[int, Path] = {}
        self.killed: list[int] = []
        self.log_paths: dict[int, str] = {}
        self._begin: dict[int, float] = {}
        self._length: dict[int, float] = {}

    def start(self, job: dict, workdir: Path, mounts: list[str]) -> RunHandle:
        self.started.append(job["name"])
        self.workdirs[job["id"]] = workdir
        self.log_paths[job["id"]] = job["log_path"]
        self._begin[job["id"]] = self.clock()
        self._length[job["id"]] = job["fake_duration_s"]
        return RunHandle(job_id=job["id"], container_id=None, pid=PID_BASE + job["id"])

    def poll(self, handle: RunHandle) -> int | None:
        if self.clock() - self._begin[handle.job_id] >= self._length[handle.job_id]:
            return 0
        return None

    def kill(self, handle: RunHandle) -> None:
        self.killed.append(handle.job_id)


@pytest.fixture
def env(tmp_path, monkeypatch):
    homes = tmp_path / "home"
    for owner in ("alice", "bob"):
        (homes / owner).mkdir(parents=True)
    monkeypatch.setattr(users, "user_home", lambda user: homes / user)
    clock = FakeClock(T0)
    store = Store(tmp_path / "saig.db")
    cfg = SimpleNamespace(
        gpu_total_gb=GPU_TOTAL_GB,
        gpu_reserve_gb=GPU_RESERVE_GB,
        watchdog_factor=1.05,
        fairshare_halflife_s=3600.0,
        idle_grace_s=60.0,
        jobs_root=tmp_path / "jobs",
        users={},
        default_limits=SimpleNamespace(max_running=100),
        mount_allowlist={},
    )
    inference = FakeInference(running=False)
    runner = FakeRunner(clock)
    gpu = FakeGpu()
    sched = Scheduler(cfg, store, gpu, inference, runner, clock=clock)
    yield SimpleNamespace(clock=clock, store=store, cfg=cfg, inference=inference, runner=runner, gpu=gpu, sched=sched)
    store.close()


def submit(env, owner, name, vram, duration=1.0, timeout_s=3600, mounts=(), workdir=None):
    spec = {
        "name": name,
        "vram": vram,
        "mounts": list(mounts),
        "timeout_s": timeout_s,
        "fake_duration_s": duration,
        "workdir": str(workdir or env.cfg.jobs_root / owner / "work"),
    }
    return env.store.add_job(owner, spec)


def advance_to(env, t):
    env.clock.now = T0 + t


def test_second_user_runs_before_first_users_backlog(env):
    for i in range(1, 6):
        submit(env, "alice", f"A{i}", BIG)
    submit(env, "bob", "B1", BIG)

    env.sched.tick()
    advance_to(env, 1)
    env.sched.tick()

    assert env.runner.started == ["A1", "B1"]
    assert len(env.store.gpu_usage("alice")) == 1


def test_backfill_starts_smaller_job_when_head_does_not_fit(env):
    submit(env, "alice", "A1", GPU_TOTAL_GB)
    submit(env, "bob", "B1", SMALL)

    env.sched.tick()

    assert env.runner.started == ["B1"]
    assert [j["name"] for j in env.store.list_jobs("alice", (QUEUED,))] == ["A1"]


def test_one_job_per_user_per_pass_and_budget_respected(env):
    submit(env, "alice", "A1", SMALL)
    submit(env, "alice", "A2", SMALL)
    submit(env, "bob", "B1", SMALL)

    env.sched.tick()

    assert env.runner.started == ["A1", "B1"]


def test_inference_paused_on_first_start_and_restarted_after_grace(env):
    env.inference.running = True
    submit(env, "alice", "A1", SMALL)

    env.sched.tick()
    assert env.inference.running is False
    assert env.inference.stops == 1

    advance_to(env, 1)
    env.sched.tick()
    advance_to(env, 30)
    env.sched.tick()
    assert env.inference.running is False

    advance_to(env, 61)
    env.sched.tick()
    assert env.inference.running is True
    assert env.inference.starts == 1


def test_inference_not_restarted_while_queue_not_empty(env):
    env.inference.running = True
    submit(env, "alice", "A1", SMALL)
    submit(env, "bob", "B1", GPU_TOTAL_GB)

    env.sched.tick()
    advance_to(env, 1)
    env.sched.tick()
    advance_to(env, 500)
    env.sched.tick()

    assert env.inference.running is False
    assert env.inference.starts == 0


def test_over_budget_job_is_killed(env):
    job_id = submit(env, "alice", "A1", SMALL, duration=100.0)
    env.sched.tick()

    env.gpu.pids = {PID_BASE + job_id: SMALL * 5}
    advance_to(env, 1)
    env.sched.tick()

    job = env.store.get_job(job_id)
    assert job["status"] == KILLED
    assert job["error"]
    assert env.runner.killed == [job_id]


def test_job_past_timeout_is_marked_timeout(env):
    job_id = submit(env, "alice", "A1", SMALL, duration=100.0, timeout_s=5)
    env.sched.tick()

    advance_to(env, 6)
    env.sched.tick()

    assert env.store.get_job(job_id)["status"] == TIMEOUT
    assert env.runner.killed == [job_id]


def test_finished_job_is_marked_done_with_gpu_seconds(env):
    job_id = submit(env, "alice", "A1", SMALL, duration=2.0)
    env.sched.tick()

    advance_to(env, 2)
    env.sched.tick()

    job = env.store.get_job(job_id)
    assert job["status"] == DONE
    assert job["exit_code"] == 0
    assert env.store.gpu_usage("alice") == [(2.0, T0 + 2)]


def test_max_running_caps_concurrent_jobs_per_user(env):
    env.cfg.default_limits.max_running = 1
    submit(env, "alice", "A1", SMALL, duration=100.0)
    submit(env, "alice", "A2", SMALL, duration=100.0)

    env.sched.tick()
    advance_to(env, 1)
    env.sched.tick()

    assert env.runner.started == ["A1"]


def test_rejected_mount_fails_job_without_starting(env):
    job_id = submit(env, "alice", "A1", SMALL, mounts=["nope:/data"])

    env.sched.tick()

    job = env.store.get_job(job_id)
    assert job["status"] == FAILED
    assert job["error"]
    assert env.runner.started == []


def test_runner_gets_job_workdir_not_owner_and_name_path(env, tmp_path):
    client_dir = tmp_path / "home" / "alice" / "proj"
    job_id = submit(env, "alice", "A1", SMALL, workdir=client_dir)

    env.sched.tick()

    assert env.runner.workdirs[job_id] == client_dir
    assert env.runner.workdirs[job_id] != env.cfg.jobs_root / "alice" / "A1"


def test_job_left_running_by_old_daemon_is_failed(env):
    job_id = submit(env, "alice", "A1", SMALL)
    env.store.set_status(job_id, RUNNING, started_at=T0 - 10)

    env.sched.tick()

    job = env.store.get_job(job_id)
    assert job["status"] == FAILED
    assert job["error"]


def test_job_log_goes_to_owner_home(env, tmp_path):
    job_id = submit(env, "alice", "A1", SMALL)

    env.sched.tick()

    assert env.runner.log_paths[job_id] == str(tmp_path / "home" / "alice" / f"saig-job-{job_id}.log")


def test_job_fails_when_owner_home_is_missing(env, tmp_path):
    job_id = submit(env, "carol", "C1", SMALL)

    env.sched.tick()

    job = env.store.get_job(job_id)
    assert job["status"] == FAILED
    assert "home folder" in job["error"] and "missing" in job["error"]
    assert env.runner.started == []
