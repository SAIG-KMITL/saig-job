from __future__ import annotations

import argparse
import os
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from saig_job.accounts.users import resolve_mounts, user_home
from saig_job.cli.client import CliError, checked, current_user, job_id_or_newest, job_row, job_rows, read_log_page, send
from saig_job.cli.format import (
    DONE,
    FAILED,
    FREE_STYLE_NONE,
    FREE_STYLE_OK,
    IN_JOB_NOTE,
    LABEL_WIDTH,
    NO_QUEUE_TEXT,
    exit_text,
    gpu_bar,
    job_time,
    label,
    plan_lines,
    print_table,
    submit_lines,
)
from saig_job.cli.parser import JOB_FILE, build_run_spec, read_job_file
from saig_job.core.color import paint, status_style
from saig_job.core.config import Config
from saig_job.daemon.protocol import TERMINAL_STATUSES
from saig_job.jobs.spec import SpecError, normalize_spec

# ============================
# Config
# ============================

FOLLOW_POLL_S = 1.0
INTERRUPTED_EXIT = 130

GUIDE = f"""\
saig-job runs your jobs on the shared GPU.

{IN_JOB_NOTE}

Start here:
  saig-job run --vram 4 -- python3 train.py    run one command (4 GB of GPU memory)
  saig-job init                                 make a job.yaml template here
  saig-job submit                               run the job.yaml in this folder
  saig-job submit -f                            same, then follow its output live
  saig-job check                                check job.yaml without running it

See what is happening:
  saig-job status                               your last 5 jobs
  saig-job queue                                all waiting and running jobs
  saig-job gpu                                  GPU memory in use and free
  saig-job logs                                 output of your newest job
  saig-job logs 12 -f                           output of job 12, follow it live
  saig-job cancel 12                            stop job 12

--vram is how much GPU memory the job needs, in GB.
Add --help after any command for its options.
"""
JOB_TEMPLATE = """\
# Only vram and one of notebook / command are required. Run "saig-job check" to validate.
notebook: train.ipynb        # runs the notebook top to bottom
# command: python train.py   # or run a command instead
vram: 4
# name: my-train          # default is the folder name
# cpus: 1
# mem: 6                  # GB
# timeout: 4h             # 30m, 4h, 90s
# mounts: ["datasets:/data:ro"]
# env: {WANDB_MODE: offline}
"""

# ============================
# Helpers
# ============================


def _job_exit_code(status: str, exit_code: Any) -> int:
    if status in (DONE, FAILED) and isinstance(exit_code, int):
        return exit_code
    return 0 if status == DONE else 1

def _follow(cfg: Config, job_id: int) -> dict[str, Any] | None:
    try:
        reply = read_log_page(cfg, job_id, 0)
        print(f"Log file: {reply['log_path']}", file=sys.stderr)
        while True:
            sys.stdout.write(reply["data"])
            sys.stdout.flush()
            if not reply["data"]:
                if reply["status"] in TERMINAL_STATUSES:
                    return reply
                time.sleep(FOLLOW_POLL_S)
            reply = read_log_page(cfg, job_id, reply["offset"])
    except KeyboardInterrupt:
        return None


def _follow_and_report(cfg: Config, job_id: int) -> int:
    reply = _follow(cfg, job_id)
    if reply is None:
        print(f"Stopped following. Job {job_id} keeps running. Cancel it with: saig-job cancel {job_id}", file=sys.stderr)
        return INTERRUPTED_EXIT
    row = job_row(cfg, job_id)
    status = reply["status"]
    painted = paint(status, status_style(status), sys.stderr)
    print(f"Job {job_id} {painted}, exit {exit_text(row)}, took {job_time(row, time.time())}", file=sys.stderr)
    return _job_exit_code(status, row.get("exit_code"))


def _submit(cfg: Config, spec: Any, follow: bool) -> int:
    reply = checked(send(cfg, {"op": "submit", "spec": spec, "workdir": os.getcwd()}))
    print("\n".join(submit_lines(reply)))
    if not follow:
        return 0
    print()
    return _follow_and_report(cfg, reply["id"])

# ============================
# Commands
# ============================


def cmd_run(cfg: Config, args: argparse.Namespace, tail: list[str]) -> int:
    return _submit(cfg, build_run_spec(args, tail), args.follow)


def cmd_submit(cfg: Config, args: argparse.Namespace, tail: list[str]) -> int:
    return _submit(cfg, read_job_file(Path(args.file)), args.follow)


def cmd_check(cfg: Config, args: argparse.Namespace, tail: list[str]) -> int:
    spec = read_job_file(Path(args.file))
    user = current_user()
    try:
        normalized = normalize_spec(spec, user, cfg, os.getcwd())
    except SpecError as err:
        raise CliError(str(err)) from err
    mounts = resolve_mounts(user, normalized["mounts"], cfg)
    print("Job file is OK. It would run like this:")
    print(label("Job:") + normalized["name"])
    print("\n".join(plan_lines(normalized, str(user_home(user)), mounts)))
    return 0


def cmd_init(cfg: Config | None, args: argparse.Namespace, tail: list[str]) -> int:
    path = Path.cwd() / JOB_FILE
    if path.exists():
        raise CliError(f"{JOB_FILE} already exists here. Edit it, or delete it to start again.")
    path.write_text(JOB_TEMPLATE)
    print(f"Created {path}.")
    print("Next: edit it, then run: saig-job check")
    return 0


def cmd_status(cfg: Config, args: argparse.Namespace, tail: list[str]) -> int:
    print_table(job_rows(cfg, args.all), show_owner=args.all)
    return 0


def cmd_queue(cfg: Config, args: argparse.Namespace, tail: list[str]) -> int:
    rows = checked(send(cfg, {"op": "queue"}))["jobs"]
    print_table(rows, show_owner=True, empty_text=NO_QUEUE_TEXT)
    return 0


def cmd_gpu(cfg: Config, args: argparse.Namespace, tail: list[str]) -> int:
    reply = checked(send(cfg, {"op": "gpu"}))
    usable = reply["card_gb"] - reply["reserve_gb"]
    free = reply["free_gb"]
    free_style = FREE_STYLE_OK if free > 0 else FREE_STYLE_NONE
    lines = [
        label("GPU:") + f"{reply['card_gb']:g} GB card, {reply['reserve_gb']:g} GB kept back",
        label("Jobs use:") + f"{reply['jobs_gb']:g} GB ({reply['running']:g} running)",
        label("Free for jobs:") + paint(f"{free:g} GB", free_style, sys.stdout),
        label("Waiting:") + f"{reply['queued']:g} jobs ({reply['my_queued']:g} yours)",
        " " * LABEL_WIDTH + gpu_bar(reply["jobs_gb"], usable),
    ]
    print("\n".join(lines))
    return 0


def cmd_logs(cfg: Config, args: argparse.Namespace, tail: list[str]) -> int:
    job_id = job_id_or_newest(cfg, args.id)
    if args.follow:
        return _follow_and_report(cfg, job_id)
    reply = read_log_page(cfg, job_id, 0)
    print(f"Log file: {reply['log_path']}", file=sys.stderr)
    sys.stdout.write(reply["data"])
    return 0


def cmd_cancel(cfg: Config, args: argparse.Namespace, tail: list[str]) -> int:
    checked(send(cfg, {"op": "cancel", "id": args.id}))
    print(f"Job {args.id} cancelled.")
    return 0


COMMANDS: dict[str, Callable[[Config, argparse.Namespace, list[str]], int]] = {
    "run": cmd_run,
    "submit": cmd_submit,
    "check": cmd_check,
    "status": cmd_status,
    "queue": cmd_queue,
    "gpu": cmd_gpu,
    "logs": cmd_logs,
    "cancel": cmd_cancel,
}
