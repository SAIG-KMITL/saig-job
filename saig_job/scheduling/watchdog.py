from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from saig_job.gpu.gpu import GpuState


def over_budget(job: dict, gpu: GpuState, pid_to_job: dict[int, int], factor: float) -> list[int]:
    used_gb = sum(gb for pid, gb in gpu.pids.items() if pid_to_job.get(pid) == job["id"])
    if used_gb > job["vram"] * factor:
        return [job["id"]]
    return []
