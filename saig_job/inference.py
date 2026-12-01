import subprocess
import urllib.request
from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

from saig_job.log import get_logger

if TYPE_CHECKING:
    from saig_job.config import Config

# ============================
# Config
# ============================

DOCKER = "docker"
DOCKER_TIMEOUT_S = 120.0
HEALTH_TIMEOUT_S = 2.0
HEALTH_OK_STATUS = 200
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


class DockerInference:
    def __init__(self, container: str, health_url: str, run=subprocess.run, fetch=urllib.request.urlopen):
        self._container = container
        self._health_url = health_url
        self._run = run
        self._fetch = fetch

    def stop(self) -> None:
        self._docker("stop")

    def start(self) -> None:
        self._docker("start")

    def is_running(self) -> bool:
        result = self._run(
            [DOCKER, "inspect", "-f", "{{.State.Running}}", self._container],
            capture_output=True,
            text=True,
            timeout=DOCKER_TIMEOUT_S,
            check=True,
        )
        return result.stdout.strip() == "true"

    def is_healthy(self) -> bool:
        try:
            with self._fetch(self._health_url, timeout=HEALTH_TIMEOUT_S) as response:
                return response.status == HEALTH_OK_STATUS
        except OSError:
            return False

    def _docker(self, verb: str) -> None:
        LOG.info("docker %s %s", verb, self._container)
        self._run(
            [DOCKER, verb, self._container],
            capture_output=True,
            timeout=DOCKER_TIMEOUT_S,
            check=True,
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
    if cfg.inference_backend == "docker":
        return DockerInference(cfg.inference_container, cfg.inference_health_url)
    if cfg.inference_backend == "fake":
        return FakeInference()
    raise ValueError(f"unknown inference_backend: {cfg.inference_backend}")
