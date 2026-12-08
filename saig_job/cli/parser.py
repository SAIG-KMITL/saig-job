from __future__ import annotations

import argparse
import shlex
from pathlib import Path
from typing import Any

import yaml

from saig_job.cli.client import CliError
from saig_job.cli.format import IN_JOB_NOTE, one_line

# ============================
# Config
# ============================

JOB_FILE = "job.yaml"
SEPARATOR = "--"
RUN_SAMPLE = "saig-job run --vram 4 -- python train.py"

# ============================
# Helpers
# ============================


def _env_pair(text: str) -> tuple[str, str]:
    if "=" not in text:
        raise argparse.ArgumentTypeError(f"env must look like KEY=VALUE, got {text!r}")
    key, value = text.split("=", 1)
    return key, value


def read_job_file(path: Path) -> Any:
    if not path.is_file():
        raise CliError(f"no {path.name} here; run: saig-job init")
    try:
        return yaml.safe_load(path.read_text())
    except yaml.YAMLError as err:
        raise CliError(f"{path} is not valid YAML: {one_line(str(err))}") from err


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
    run.add_argument(
        "-f", "--follow", action="store_true", help="after submitting, follow the output until the job ends"
    )

    submit = sub.add_parser("submit", help=f"submit {JOB_FILE} from this folder")
    submit.add_argument("file", nargs="?", default=JOB_FILE)
    submit.add_argument(
        "-f", "--follow", action="store_true", help="after submitting, follow the output until the job ends"
    )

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

    sub.add_parser("check", help=f"validate {JOB_FILE} without submitting").add_argument(
        "file", nargs="?", default=JOB_FILE
    )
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
