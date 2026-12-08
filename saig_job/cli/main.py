from __future__ import annotations

import sys
from pathlib import Path

from saig_job.cli.client import CliError
from saig_job.cli.commands import COMMANDS, GUIDE, INTERRUPTED_EXIT, cmd_init
from saig_job.cli.format import one_line
from saig_job.cli.parser import RUN_SAMPLE, parse_args
from saig_job.core.color import paint
from saig_job.core.config import Config, config_path, load_config

# ============================
# Helpers
# ============================


def _load_config(path_arg: Path | None) -> Config:
    path = config_path(path_arg)
    try:
        return load_config(path)
    except FileNotFoundError as err:
        raise CliError(f"no config at {path}; run the installer, or set SAIG_JOB_CONFIG or pass --config") from err
    except ValueError as err:
        raise CliError(f"bad config {path}: {one_line(str(err))}") from err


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
