import subprocess
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from saig_job.core.config import Config

# ============================
# Config
# ============================

NVIDIA_SMI = "nvidia-smi"
MEMORY_QUERY = ["--query-gpu=memory.total,memory.used", "--format=csv,noheader,nounits"]
APPS_QUERY = ["--query-compute-apps=pid,used_memory", "--format=csv,noheader,nounits"]
SMI_TIMEOUT_S = 10.0
MIB_PER_GB = 1024.0
NOT_AVAILABLE = "[N/A]"

# ============================
# Types
# ============================


@dataclass
class GpuState:
    total_gb: float
    used_gb: float
    pids: dict[int, float] = field(default_factory=dict)


class GpuBackend(Protocol):
    def read(self) -> GpuState: ...


# ============================
# Helpers
# ============================


def _rows(text: str) -> list[list[str]]:
    return [
        [cell.strip() for cell in line.split(",")]
        for line in text.splitlines()
        if line.strip()
    ]


def parse_memory(text: str) -> tuple[float, float]:
    rows = _rows(text)
    if not rows:
        raise ValueError("nvidia-smi returned no GPU memory rows")
    total_mib, used_mib = (float(cell) for cell in rows[0])
    return total_mib / MIB_PER_GB, used_mib / MIB_PER_GB


def parse_apps(text: str) -> dict[int, float]:
    pids: dict[int, float] = {}
    for pid, used in _rows(text):
        if used == NOT_AVAILABLE:
            continue
        key = int(pid)
        pids[key] = pids.get(key, 0.0) + float(used) / MIB_PER_GB
    return pids


# ============================
# Main logic
# ============================


class NvidiaSmiGpu:
    def __init__(self, run=subprocess.run):
        self._run = run

    def read(self) -> GpuState:
        total_gb, used_gb = parse_memory(self._query(MEMORY_QUERY))
        pids = parse_apps(self._query(APPS_QUERY))
        return GpuState(total_gb=total_gb, used_gb=used_gb, pids=pids)

    def _query(self, args: list[str]) -> str:
        result = self._run(
            [NVIDIA_SMI, *args],
            capture_output=True,
            text=True,
            timeout=SMI_TIMEOUT_S,
            check=True,
        )
        return result.stdout


@dataclass
class FakeGpu:
    total_gb: float
    used_gb: float = 0.0
    pids: dict[int, float] = field(default_factory=dict)

    def read(self) -> GpuState:
        return GpuState(total_gb=self.total_gb, used_gb=self.used_gb, pids=dict(self.pids))


def make_gpu_backend(cfg: "Config") -> GpuBackend:
    if cfg.gpu_backend == "nvidia-smi":
        return NvidiaSmiGpu()
    if cfg.gpu_backend == "fake":
        return FakeGpu(total_gb=cfg.gpu_total_gb)
    raise ValueError(f"unknown gpu_backend: {cfg.gpu_backend}")
