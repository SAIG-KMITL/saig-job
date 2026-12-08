from __future__ import annotations

import argparse
import json
import os
import shlex
import socket
import sys
import time
from pathlib import Path
from typing import Any, Callable

import yaml

from saig_job.core.color import paint, status_style
from saig_job.core.config import Config, format_duration, load_config
from saig_job.daemon.protocol import TERMINAL_STATUSES
from saig_job.jobs.spec import SpecError, normalize_spec
from saig_job.core.config import config_path
from saig_job.jobs.notebook import REQUIREMENTS_FILE
from saig_job.runtime.runner import WORKDIR_TARGET
from saig_job.accounts.users import RO, RW, resolve_mounts, user_home, username_for_uid

# ============================
# Config
# ============================

JOB_FILE = "job.yaml"
SEPARATOR = "--"
FOLLOW_POLL_S = 1.0
INTERRUPTED_EXIT = 130
SOCKET_TIMEOUT_S = 30.0
RUN_EXAMPLE = "saig-job run --vram 4 -- <command>"
RUN_SAMPLE = "saig-job run --vram 4 -- python train.py"
LABEL_WIDTH = 16
NO_ERROR_TEXT = "saig-jobd returned an error with no message. Check its log: journalctl -u saig-jobd -n 20"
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
# Types
# ============================


class CliError(Exception):
    pass


# ============================
# Helpers
# ============================


def _env_pair(text: str) -> tuple[str, str]:
    if "=" not in text:
        raise argparse.ArgumentTypeError(f"env must look like KEY=VALUE, got {text!r}")
    key, value = text.split("=", 1)
    return key, value


def _load_config(path_arg: Path | None) -> Config:
    path = config_path(path_arg)
    try:
        return load_config(path)
    except FileNotFoundError as err:
        raise CliError(f"no config at {path}; run the installer, or set SAIG_JOB_CONFIG or pass --config") from err
    except ValueError as err:
        raise CliError(f"bad config {path}: {_one_line(str(err))}") from err


def _current_user() -> str:
    return username_for_uid(os.getuid())


def _read_job_file(path: Path) -> Any:
    if not path.is_file():
        raise CliError(f"no {path.name} here; run: saig-job init")
    try:
        return yaml.safe_load(path.read_text())
    except yaml.YAMLError as err:
        raise CliError(f"{path} is not valid YAML: {_one_line(str(err))}") from err


def _one_line(text: str) -> str:
    return " ".join(text.split())


def send(cfg: Config, request: dict[str, Any]) -> dict[str, Any]:
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
            conn.settimeout(SOCKET_TIMEOUT_S)
            conn.connect(str(cfg.socket_path))
            conn.sendall(json.dumps(request).encode() + b"\n")
            with conn.makefile("rb") as reader:
                reply = reader.readline()
    except (FileNotFoundError, ConnectionRefusedError) as err:
        raise CliError(f"saig-jobd is not running (no socket at {cfg.socket_path}); start the daemon and try again") from err
    except OSError as err:
        raise CliError(f"saig-jobd did not answer on {cfg.socket_path}: {_one_line(str(err))}") from err
    if not reply:
        raise CliError("saig-jobd closed the connection without answering. Check its log: journalctl -u saig-jobd -n 20")
    return json.loads(reply)


def _checked(reply: dict[str, Any]) -> dict[str, Any]:
    if not reply.get("ok"):
        raise CliError(reply.get("error") or NO_ERROR_TEXT)
    return reply


def _job_rows(cfg: Config, show_all: bool = False) -> list[dict[str, Any]]:
    return _checked(send(cfg, {"op": "status", "all": show_all}))["jobs"]


def _job_row(cfg: Config, job_id: int) -> dict[str, Any]:
    return next((row for row in _job_rows(cfg) if row.get("id") == job_id), {})


def _newest_job_id(cfg: Config) -> int:
    rows = _job_rows(cfg)
    if not rows:
        raise CliError(NO_JOBS_TEXT)
    return max(row["id"] for row in rows)


def _job_id_or_newest(cfg: Config, job_id: int | None) -> int:
    return _newest_job_id(cfg) if job_id is None else job_id


def _exit_text(row: dict[str, Any]) -> str:
    code = row.get("exit_code")
    return "-" if code is None else str(code)


def _job_time(row: dict[str, Any], now: float) -> str:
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
    return ["ID", "STATUS"] + owner + ["NAME", "VRAM (GB)", "TIME", "EXIT"]


def _table_cells(row: dict[str, Any], show_owner: bool, now: float) -> list[tuple[str, str]]:
    status = str(row.get("status"))
    cells = [(str(row.get("id")), ""), (status, status_style(status))]
    if show_owner:
        cells.append((str(row.get("owner")), ""))
    cells += [
        (str(row.get("name")), ""),
        (str(row.get("vram")), ""),
        (_job_time(row, now), ""),
        (_exit_text(row), ""),
    ]
    return cells


def _pad_and_paint(cell: tuple[str, str], width: int) -> str:
    text, style = cell
    return paint(text.ljust(width), style, sys.stdout)


def _print_table(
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
        print("  ".join(_pad_and_paint(cell, width) for cell, width in zip(line, widths)).rstrip())


def _job_exit_code(status: str, exit_code: Any) -> int:
    if status in (DONE, FAILED) and isinstance(exit_code, int):
        return exit_code
    return 0 if status == DONE else 1


def _gpu_bar(used: float, total: float) -> str:
    share = used / total if total > 0 else 0
    filled = round(GPU_BAR_WIDTH * min(max(share, 0), 1))
    bar = GPU_BAR_FILL * filled + GPU_BAR_EMPTY * (GPU_BAR_WIDTH - filled)
    return f"[{bar}] {used:g}/{total:g} GB"


# ============================
# Parsing
# ============================


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="saig-job",
        description=f"Run GPU jobs on the shared card. {IN_JOB_NOTE}",
    )
    parser.add_argument("--config", type=Path, default=None, help="config file (or set SAIG_JOB_CONFIG)")
    sub = parser.add_subparsers(dest="command")

    run = sub.add_parser("run", help="run a command as a job: saig-job run --vram 4 -- python train.py")
    run.add_argument("--vram", type=float, required=True, help="GPU memory in GB")
    run.add_argument("--name", help="job name")
    run.add_argument("--cpus", type=float, help="CPU count")
    run.add_argument("--mem", type=float, help="RAM in GB")
    run.add_argument("--timeout", help="time limit, like 30m, 4h or 90s")
    run.add_argument("--mount", dest="mounts", action="append", help="NAME:/container/path[:ro], repeatable")
    run.add_argument("--env", action="append", type=_env_pair, help="KEY=VALUE, repeatable")
    run.add_argument("-f", "--follow", action="store_true", help="after submitting, follow the output until the job ends")

    submit = sub.add_parser("submit", help=f"submit {JOB_FILE} from this folder")
    submit.add_argument("file", nargs="?", default=JOB_FILE)
    submit.add_argument("-f", "--follow", action="store_true", help="after submitting, follow the output until the job ends")

    sub.add_parser("init", help=f"write a {JOB_FILE} template here")

    status = sub.add_parser("status", help="list your last 5 jobs")
    status.add_argument("--all", action="store_true", help="admins: list all users' last 5 jobs")

    sub.add_parser("queue", help="list all waiting and running jobs, from every user")

    sub.add_parser("gpu", help="show GPU memory in use and free")

    logs = sub.add_parser("logs", help="show a job's output (default: your newest job)")
    logs.add_argument("id", type=int, nargs="?", default=None)
    logs.add_argument("-f", "--follow", action="store_true", help="keep reading until the job ends")

    cancel = sub.add_parser("cancel", help="cancel a queued or running job")
    cancel.add_argument("id", type=int)

    sub.add_parser("check", help=f"validate {JOB_FILE} without submitting").add_argument("file", nargs="?", default=JOB_FILE)
    return parser


def _split_at_separator(argv: list[str]) -> tuple[list[str], list[str]]:
    if SEPARATOR not in argv:
        return argv, []
    index = argv.index(SEPARATOR)
    return argv[:index], argv[index + 1 :]


def parse_args(argv: list[str]) -> tuple[argparse.Namespace, list[str]]:
    head, tail = _split_at_separator(argv)
    return build_parser().parse_args(head), tail


def build_run_spec(args: argparse.Namespace, tail: list[str]) -> dict[str, Any]:
    if not tail:
        raise CliError(f"Missing command.\nExample: {RUN_SAMPLE}")
    spec: dict[str, Any] = {"command": shlex.join(tail), "vram": args.vram}
    optional = {
        "name": args.name,
        "cpus": args.cpus,
        "mem": args.mem,
        "timeout": args.timeout,
        "mounts": args.mounts,
        "env": dict(args.env) if args.env else None,
    }
    spec.update({key: value for key, value in optional.items() if value is not None})
    return spec


# ============================
# Main logic
# ============================


def _label(text: str) -> str:
    return paint(text.ljust(LABEL_WIDTH), "dim", sys.stdout)


def format_mount(entry: str) -> str:
    host, target, mode = entry.rsplit(":", 2)
    access = MOUNT_ACCESS[mode]
    return _label("Extra folder:") + f"{host} -> {target} ({access})"


def _notebook_line(spec: dict[str, Any]) -> list[str]:
    if not spec.get("notebook"):
        return []
    has_requirements = (Path(spec["workdir"]) / REQUIREMENTS_FILE).is_file()
    note = f" (packages from {REQUIREMENTS_FILE} installed first)" if has_requirements else ""
    return [_label("Notebook:") + f"{spec['notebook']}{note}"]


def _plan_lines(spec: dict[str, Any], home: str, mounts: list[str], time_note: str = "") -> list[str]:
    time_limit = " ".join(part for part in (format_duration(spec["timeout_s"]), time_note) if part)
    lines = [
        _label("Uses:") + f"{spec['vram']:g} GB GPU memory, {_count(spec['cpus'], 'CPU')}, {spec['mem_gb']:g} GB RAM",
        _label("Time limit:") + time_limit,
        _label("Folder in job:") + f"{spec['workdir']}  ->  {WORKDIR_TARGET}  {FOLDER_MODE}",
        _label("Home in job:") + f"{home}  ->  {home}  {HOME_MODE}",
    ]
    return lines + _notebook_line(spec) + [format_mount(entry) for entry in mounts]


def _submit_lines(reply: dict[str, Any]) -> list[str]:
    job_id = reply["id"]
    lines = [
        paint(f"Submitted job {job_id}", "bold green", sys.stdout),
        _label("Job:") + f"{reply['name']} (job {job_id})",
    ]
    return lines + _plan_lines(reply, reply["home"], reply["mounts"], "(job stops after this)")


def _count(number: float, noun: str) -> str:
    return f"{number:g} {noun}" if number == 1 else f"{number:g} {noun}s"


def _follow(cfg: Config, job_id: int) -> dict[str, Any] | None:
    try:
        reply = _read_log_page(cfg, job_id, 0)
        print(f"Log file: {reply['log_path']}", file=sys.stderr)
        while True:
            sys.stdout.write(reply["data"])
            sys.stdout.flush()
            if not reply["data"]:
                if reply["status"] in TERMINAL_STATUSES:
                    return reply
                time.sleep(FOLLOW_POLL_S)
            reply = _read_log_page(cfg, job_id, reply["offset"])
    except KeyboardInterrupt:
        return None


def _follow_and_report(cfg: Config, job_id: int) -> int:
    reply = _follow(cfg, job_id)
    if reply is None:
        print(f"Stopped following. Job {job_id} keeps running. Cancel it with: saig-job cancel {job_id}", file=sys.stderr)
        return INTERRUPTED_EXIT
    row = _job_row(cfg, job_id)
    status = reply["status"]
    painted = paint(status, status_style(status), sys.stderr)
    print(f"Job {job_id} {painted}, exit {_exit_text(row)}, took {_job_time(row, time.time())}", file=sys.stderr)
    return _job_exit_code(status, row.get("exit_code"))


def _submit(cfg: Config, spec: Any, follow: bool) -> int:
    reply = _checked(send(cfg, {"op": "submit", "spec": spec, "workdir": os.getcwd()}))
    print("\n".join(_submit_lines(reply)))
    if not follow:
        return 0
    print()
    return _follow_and_report(cfg, reply["id"])


def cmd_run(cfg: Config, args: argparse.Namespace, tail: list[str]) -> int:
    return _submit(cfg, build_run_spec(args, tail), args.follow)


def cmd_submit(cfg: Config, args: argparse.Namespace, tail: list[str]) -> int:
    return _submit(cfg, _read_job_file(Path(args.file)), args.follow)


def cmd_check(cfg: Config, args: argparse.Namespace, tail: list[str]) -> int:
    spec = _read_job_file(Path(args.file))
    user = _current_user()
    try:
        normalized = normalize_spec(spec, user, cfg, os.getcwd())
    except SpecError as err:
        raise CliError(str(err)) from err
    mounts = resolve_mounts(user, normalized["mounts"], cfg)
    print("Job file is OK. It would run like this:")
    print(_label("Job:") + normalized["name"])
    print("\n".join(_plan_lines(normalized, str(user_home(user)), mounts)))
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
    _print_table(_job_rows(cfg, args.all), show_owner=args.all)
    return 0


def cmd_queue(cfg: Config, args: argparse.Namespace, tail: list[str]) -> int:
    rows = _checked(send(cfg, {"op": "queue"}))["jobs"]
    _print_table(rows, show_owner=True, empty_text=NO_QUEUE_TEXT)
    return 0


def cmd_gpu(cfg: Config, args: argparse.Namespace, tail: list[str]) -> int:
    reply = _checked(send(cfg, {"op": "gpu"}))
    usable = reply["card_gb"] - reply["reserve_gb"]
    free = reply["free_gb"]
    free_style = FREE_STYLE_OK if free > 0 else FREE_STYLE_NONE
    lines = [
        _label("GPU:") + f"{reply['card_gb']:g} GB card, {reply['reserve_gb']:g} GB kept back",
        _label("Jobs use:") + f"{reply['jobs_gb']:g} GB ({reply['running']:g} running)",
        _label("Free for jobs:") + paint(f"{free:g} GB", free_style, sys.stdout),
        _label("Waiting:") + f"{reply['queued']:g} jobs ({reply['my_queued']:g} yours)",
        " " * LABEL_WIDTH + _gpu_bar(reply["jobs_gb"], usable),
    ]
    print("\n".join(lines))
    return 0


def _read_log_page(cfg: Config, job_id: int, offset: int) -> dict[str, Any]:
    return _checked(send(cfg, {"op": "logs", "id": job_id, "offset": offset}))


def cmd_logs(cfg: Config, args: argparse.Namespace, tail: list[str]) -> int:
    job_id = _job_id_or_newest(cfg, args.id)
    if args.follow:
        return _follow_and_report(cfg, job_id)
    reply = _read_log_page(cfg, job_id, 0)
    print(f"Log file: {reply['log_path']}", file=sys.stderr)
    sys.stdout.write(reply["data"])
    return 0


def cmd_cancel(cfg: Config, args: argparse.Namespace, tail: list[str]) -> int:
    _checked(send(cfg, {"op": "cancel", "id": args.id}))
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

# ============================
# Entry point
# ============================


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    try:
        args, tail = parse_args(argv)
        if args.command is None:
            print(GUIDE, end="")
            return 0
        if args.command != "run" and tail:
            raise CliError(f"Only run takes a command after --. Example: {RUN_SAMPLE}")
        if args.command == "init":
            return cmd_init(None, args, tail)
        cfg = _load_config(args.config)
        return COMMANDS[args.command](cfg, args, tail)
    except CliError as err:
        print(paint(f"saig-job: {err}", "red", sys.stderr), file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print(file=sys.stderr)
        return INTERRUPTED_EXIT


if __name__ == "__main__":
    raise SystemExit(main())
