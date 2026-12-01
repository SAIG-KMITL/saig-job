import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from saig_job.gpu import (
    APPS_QUERY,
    MEMORY_QUERY,
    FakeGpu,
    NvidiaSmiGpu,
    make_gpu_backend,
    parse_apps,
    parse_memory,
)
from saig_job.inference import CommandInference, FakeInference, make_inference_controller
from saig_job.runner import (
    DockerRunner,
    FakeRunner,
    RunHandle,
    build_run_command,
    make_runner,
)

DEFAULTS = SimpleNamespace(image="base:latest", cpus=1.0, mem_gb=4.0, timeout_s=3600)


def completed(stdout: str = "") -> subprocess.CompletedProcess:
    return subprocess.CompletedProcess(args=[], returncode=0, stdout=stdout, stderr="")


class Recorder:
    def __init__(self, stdout: str = ""):
        self.calls: list[list[str]] = []
        self.stdout = stdout

    def __call__(self, argv, **kwargs):
        self.calls.append(list(argv))
        return completed(self.stdout)


# ============================
# GPU
# ============================


def test_parse_memory_converts_mib_to_gb():
    assert parse_memory("32768, 1024\n") == (32.0, 1.0)


def test_parse_memory_rejects_empty():
    with pytest.raises(ValueError):
        parse_memory("")


def test_parse_apps_sums_per_pid_and_skips_na():
    text = "1234, 2048\n1234, 1024\n5678, [N/A]\n"
    assert parse_apps(text) == {1234: 3.0}


def test_parse_apps_empty_is_no_pids():
    assert parse_apps("") == {}


def test_nvidia_smi_reads_both_queries():
    class Run:
        def __init__(self):
            self.calls = []

        def __call__(self, argv, **kwargs):
            self.calls.append(argv)
            if argv[1].startswith("--query-gpu"):
                return completed("32768, 2048\n")
            return completed("42, 1024\n")

    run = Run()
    state = NvidiaSmiGpu(run=run).read()

    assert run.calls == [
        ["nvidia-smi", *MEMORY_QUERY],
        ["nvidia-smi", *APPS_QUERY],
    ]
    assert state.total_gb == 32.0
    assert state.used_gb == 2.0
    assert state.pids == {42: 1.0}


def test_fake_gpu_settable_used():
    gpu = FakeGpu(total_gb=32.0)
    gpu.used_gb = 12.5
    gpu.pids[7] = 12.5
    state = gpu.read()
    assert (state.total_gb, state.used_gb, state.pids) == (32.0, 12.5, {7: 12.5})


def test_make_gpu_backend_selects_by_config():
    assert isinstance(make_gpu_backend(SimpleNamespace(gpu_backend="nvidia-smi", gpu_total_gb=32.0)), NvidiaSmiGpu)
    fake = make_gpu_backend(SimpleNamespace(gpu_backend="fake", gpu_total_gb=24.0))
    assert isinstance(fake, FakeGpu)
    assert fake.total_gb == 24.0
    with pytest.raises(ValueError):
        make_gpu_backend(SimpleNamespace(gpu_backend="bogus", gpu_total_gb=32.0))


# ============================
# Inference
# ============================


def test_on_busy_and_on_free_run_configured_commands(tmp_path):
    busy_marker = tmp_path / "busy"
    free_marker = tmp_path / "free"
    controller = CommandInference(f"touch {busy_marker}", f"touch {free_marker}", "")
    controller.stop()
    assert busy_marker.exists() and not free_marker.exists()
    controller.start()
    assert free_marker.exists()


def test_failing_command_raises_with_stderr(tmp_path):
    controller = CommandInference("echo nope >&2; false", "true", "")
    with pytest.raises(RuntimeError, match="on_busy.*exit 1.*nope"):
        controller.stop()


def test_failing_start_command_raises():
    controller = CommandInference("true", "false", "")
    with pytest.raises(RuntimeError, match="on_free"):
        controller.start()


def test_empty_command_is_skipped():
    controller = CommandInference("", "", "")
    controller.stop()
    controller.start()
    assert controller.is_running() is True


def test_no_health_command_follows_last_command_state():
    controller = CommandInference("true", "true", "")
    assert controller.is_healthy() is True
    assert controller.is_running() is True
    controller.stop()
    assert controller.is_healthy() is False
    assert controller.is_running() is False
    controller.start()
    assert controller.is_running() is True


def test_health_command_exit_code_decides():
    assert CommandInference("true", "true", "true").is_healthy() is True
    assert CommandInference("true", "true", "false").is_healthy() is False


def test_health_command_drives_is_running():
    controller = CommandInference("true", "true", "false")
    controller.stop()
    assert controller.is_running() is False
    assert CommandInference("true", "true", "true").is_running() is True


def test_fake_inference_flag():
    controller = FakeInference()
    assert controller.is_running() and controller.is_healthy()
    controller.stop()
    assert not controller.is_running() and not controller.is_healthy()
    controller.start()
    assert controller.is_running()


def test_make_inference_controller_builds_command_controller():
    cfg = SimpleNamespace(on_busy_cmd="true", on_free_cmd="true", inference_health_cmd="")
    assert isinstance(make_inference_controller(cfg), CommandInference)


# ============================
# Runner
# ============================


def test_build_run_command_exact_list(tmp_path):
    job = {"id": 3, "command": "python train.py --epochs 20", "image": "my-train:1", "cpus": 2, "mem": 6}
    cmd = build_run_command(job, tmp_path, ["/host/data:/data:ro"], DEFAULTS, "saigjob-3")
    assert cmd == [
        "docker", "run", "--rm",
        "--gpus", "device=0",
        "--cpus", "2",
        "--memory", "6g",
        "--name", "saigjob-3",
        "-v", f"{tmp_path}:/work",
        "-w", "/work",
        "-v", "/host/data:/data:ro",
        "my-train:1",
        "python", "train.py", "--epochs", "20",
    ]


def test_build_run_command_uses_defaults_and_env(tmp_path):
    job = {"id": 4, "command": "echo 'hi there'", "env": {"WANDB_MODE": "offline"}}
    cmd = build_run_command(job, tmp_path, [], DEFAULTS, "saigjob-4")
    assert "--cpus" in cmd and cmd[cmd.index("--cpus") + 1] == "1"
    assert cmd[cmd.index("--memory") + 1] == "4g"
    assert cmd[cmd.index("-e") + 1] == "WANDB_MODE=offline"
    assert cmd[cmd.index("base:latest") + 1 :] == ["echo", "hi there"]


class FakePopen:
    def __init__(self, cmd, stdin, stdout, stderr):
        self.cmd = cmd
        self.pid = 4321
        self.code = None

    def poll(self):
        return self.code


def test_docker_runner_start_poll_kill(tmp_path):
    procs = []
    run = Recorder()

    def popen(cmd, **kwargs):
        proc = FakePopen(cmd, **kwargs)
        procs.append(proc)
        return proc

    runner = DockerRunner(DEFAULTS, tmp_path / "logs", popen=popen, run=run)
    job = {"id": 9, "command": "true"}
    handle = runner.start(job, tmp_path, [])

    assert handle == RunHandle(job_id=9, container_id="saigjob-9", pid=4321)
    assert procs[0].cmd[procs[0].cmd.index("--name") + 1] == "saigjob-9"
    assert (tmp_path / "logs" / "9.log").exists()

    assert runner.poll(handle) is None
    procs[0].code = 0
    assert runner.poll(handle) == 0

    runner.kill(handle)
    assert run.calls == [["docker", "kill", "saigjob-9"]]


def test_fake_runner_finishes_after_duration_and_kill():
    now = [100.0]
    runner = FakeRunner(clock=lambda: now[0])
    quick = runner.start({"id": 1, "fake_duration_s": 5}, Path("."), [])
    default = runner.start({"id": 2}, Path("."), [])

    assert runner.poll(quick) is None
    now[0] = 101.0
    assert runner.poll(default) == 0
    assert runner.poll(quick) is None
    now[0] = 105.0
    assert runner.poll(quick) == 0

    runner.kill(quick)
    assert runner.poll(quick) == -9


def test_make_runner_selects_by_config(tmp_path):
    cfg = SimpleNamespace(runner_backend="docker", defaults=DEFAULTS, state_dir=tmp_path)
    assert isinstance(make_runner(cfg), DockerRunner)
    cfg.runner_backend = "fake"
    assert isinstance(make_runner(cfg), FakeRunner)
    cfg.runner_backend = "bogus"
    with pytest.raises(ValueError):
        make_runner(cfg)
