from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Any

from saig_job.accounts.users import RO, RW
from saig_job.core.color import paint, status_style
from saig_job.core.config import format_duration
from saig_job.daemon.protocol import TERMINAL_STATUSES
from saig_job.jobs.notebook import REQUIREMENTS_FILE
from saig_job.runtime.runner import WORKDIR_TARGET

# ============================
# Config
# ============================

RUN_EXAMPLE = "saig-job run --vram 4 -- <command>"
LABEL_WIDTH = 16
MOUNT_ACCESS = {RO: "read only", RW: "read and write"}
FOLDER_MODE = "(read and write)"
HOME_MODE = "(read and write, saved between jobs)"
RUNNING = "running"
DONE = "done"
FAILED = "failed"
NO_JOBS_TEXT = f"No jobs yet. Start one with: {RUN_EXAMPLE}"
NO_QUEUE_TEXT = "Nothing is queued or running."
GPU_BAR_WIDTH = 30
GPU_BAR_FILL = "#"
GPU_BAR_EMPTY = "."
FREE_STYLE_OK = "green"
FREE_STYLE_NONE = "yellow"
IN_JOB_NOTE = (
    f"Inside a job, your current folder is at {WORKDIR_TARGET} and your home folder is at the same path, "
    "so caches such as ~/.cache and pip install --user are kept between jobs."
)

# ============================
# Helpers
# ============================


def one_line(text: str) -> str:
    return " ".join(text.split())


def exit_text(row: dict[str, Any]) -> str:
    code = row.get("exit_code")
    return "-" if code is None else str(code)


def job_time(row: dict[str, Any], now: float) -> str:
    started = row.get("started_at")
    if started is None:
        return "-"
    if row.get("status") == RUNNING:
        return format_duration(int(now - started))
    finished = row.get("finished_at")
    if row.get("status") in TERMINAL_STATUSES and finished is not None:
        return format_duration(int(finished - started))
    return "-"


def _table_columns(show_owner: bool) -> list[str]:
    owner = ["OWNER"] if show_owner else []
    return ["ID", "STATUS", *owner, "NAME", "VRAM (GB)", "TIME", "EXIT"]


def _table_cells(row: dict[str, Any], show_owner: bool, now: float) -> list[tuple[str, str]]:
    status = str(row.get("status"))
    cells = [(str(row.get("id")), ""), (status, status_style(status))]
    if show_owner:
        cells.append((str(row.get("owner")), ""))
    cells += [
        (str(row.get("name")), ""),
        (str(row.get("vram")), ""),
        (job_time(row, now), ""),
        (exit_text(row), ""),
    ]
    return cells


def _pad_and_paint(cell: tuple[str, str], width: int) -> str:
    text, style = cell
    return paint(text.ljust(width), style, sys.stdout)


def print_table(
    rows: list[dict[str, Any]], show_owner: bool = False, now: float | None = None, empty_text: str = NO_JOBS_TEXT
) -> None:
    if not rows:
        print(empty_text)
        return
    clock = time.time() if now is None else now
    header = [(name, "") for name in _table_columns(show_owner)]
    lines = [header] + [_table_cells(row, show_owner, clock) for row in rows]
    widths = [max(len(line[column][0]) for line in lines) for column in range(len(header))]
    for line in lines:
        print("  ".join(_pad_and_paint(cell, width) for cell, width in zip(line, widths, strict=True)).rstrip())


def gpu_bar(used: float, total: float) -> str:
    share = used / total if total > 0 else 0
    filled = round(GPU_BAR_WIDTH * min(max(share, 0), 1))
    bar = GPU_BAR_FILL * filled + GPU_BAR_EMPTY * (GPU_BAR_WIDTH - filled)
    return f"[{bar}] {used:g}/{total:g} GB"


# ============================
# Formatting
# ============================


def label(text: str) -> str:
    return paint(text.ljust(LABEL_WIDTH), "dim", sys.stdout)


def format_mount(entry: str) -> str:
    host, target, mode = entry.rsplit(":", 2)
    access = MOUNT_ACCESS[mode]
    return label("Extra folder:") + f"{host} -> {target} ({access})"


def _notebook_line(spec: dict[str, Any]) -> list[str]:
    if not spec.get("notebook"):
        return []
    has_requirements = (Path(spec["workdir"]) / REQUIREMENTS_FILE).is_file()
    note = f" (packages from {REQUIREMENTS_FILE} installed first)" if has_requirements else ""
    return [label("Notebook:") + f"{spec['notebook']}{note}"]


def plan_lines(spec: dict[str, Any], home: str, mounts: list[str], time_note: str = "") -> list[str]:
    time_limit = " ".join(part for part in (format_duration(spec["timeout_s"]), time_note) if part)
    lines = [
        label("Uses:") + f"{spec['vram']:g} GB GPU memory, {_count(spec['cpus'], 'CPU')}, {spec['mem_gb']:g} GB RAM",
        label("Time limit:") + time_limit,
        label("Folder in job:") + f"{spec['workdir']}  ->  {WORKDIR_TARGET}  {FOLDER_MODE}",
        label("Home in job:") + f"{home}  ->  {home}  {HOME_MODE}",
    ]
    return lines + _notebook_line(spec) + [format_mount(entry) for entry in mounts]


def submit_lines(reply: dict[str, Any]) -> list[str]:
    job_id = reply["id"]
    lines = [
        paint(f"Submitted job {job_id}", "bold green", sys.stdout),
        label("Job:") + f"{reply['name']} (job {job_id})",
    ]
    return lines + plan_lines(reply, reply["home"], reply["mounts"], "(job stops after this)")


def _count(number: float, noun: str) -> str:
    return f"{number:g} {noun}" if number == 1 else f"{number:g} {noun}s"
