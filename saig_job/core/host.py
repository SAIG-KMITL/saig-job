import os
from pathlib import Path

MEMINFO_PATH = Path("/proc/meminfo")
KB_PER_GB = 1024 * 1024


def parse_mem_total_gb(meminfo: str) -> float | None:
    for line in meminfo.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0] == "MemTotal:" and parts[1].isdigit():
            return round(int(parts[1]) / KB_PER_GB, 1)
    return None


def read_mem_total_gb(path: Path = MEMINFO_PATH) -> float | None:
    try:
        return parse_mem_total_gb(path.read_text())
    except OSError:
        return None


def host_resources(meminfo_path: Path = MEMINFO_PATH) -> dict[str, int | float | None]:
    return {"cpus": os.cpu_count(), "mem_gb": read_mem_total_gb(meminfo_path)}
