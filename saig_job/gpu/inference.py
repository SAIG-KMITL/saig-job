import subprocess
from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

from saig_job.core.log import get_logger

if TYPE_CHECKING:
    from saig_job.core.config import Config

# ============================
# Config
# ============================

COMMAND_TIMEOUT_S = 120.0
HEALTH_TIMEOUT_S = 10.0
LOG = get_logger("inference")

# ============================
# Types
# ============================


class InferenceController(Protocol):
    def stop(self) -> None: ...
    def start(self) -> None: ...
    def is_healthy(self) -> bool: ...
    def is_running(self) -> bool: ...


# ============================
# Main logic
# ============================


class CommandInference:
    def __init__(self, on_busy_cmd: str, on_free_cmd: str, health_cmd: str, run=subprocess.run):
        self._on_busy_cmd = on_busy_cmd
        self._on_free_cmd = on_free_cmd
        self._health_cmd = health_cmd
        self._run = run
        self._running = True

    def stop(self) -> None:
        self._run_shell("on_busy", self._on_busy_cmd, COMMAND_TIMEOUT_S)
        self._running = False

    def start(self) -> None:
        self._run_shell("on_free", self._on_free_cmd, COMMAND_TIMEOUT_S)
        self._running = True

    def is_healthy(self) -> bool:
        if not self._health_cmd:
            return self._running
        try:
            result = self._run(self._health_cmd, shell=True, capture_output=True, timeout=HEALTH_TIMEOUT_S, check=False)
        except subprocess.TimeoutExpired:
            return False
        return result.returncode == 0

    def is_running(self) -> bool:
        if self._health_cmd:
            return self.is_healthy()
        return self._running

    def _run_shell(self, action: str, command: str, timeout: float) -> None:
        if not command:
            return
        LOG.info("inference %s: %s", action, command)
        result = self._run(command, shell=True, capture_output=True, text=True, timeout=timeout, check=False)
        if result.returncode != 0:
            raise RuntimeError(
                f"inference {action} command failed (exit {result.returncode}): {command}: {result.stderr.strip()}"
            )


@dataclass
class FakeInference:
    running: bool = True

    def stop(self) -> None:
        self.running = False

    def start(self) -> None:
        self.running = True

    def is_healthy(self) -> bool:
        return self.running

    def is_running(self) -> bool:
        return self.running


def make_inference_controller(cfg: "Config") -> InferenceController:
    return CommandInference(cfg.on_busy_cmd, cfg.on_free_cmd, cfg.inference_health_cmd)
