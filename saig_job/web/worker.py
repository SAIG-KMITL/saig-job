from __future__ import annotations

import argparse
import importlib
import socket
import sys
from pathlib import Path

from saig_job.accounts.identity import assert_dropped
from saig_job.web.fileops import register_operations
from saig_job.web.privdrop import WorkerContext, register, serve

# ============================
# Helpers
# ============================


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="saig-job-worker")
    parser.add_argument("--fd", type=int, required=True)
    parser.add_argument("--uid", type=int, required=True)
    parser.add_argument("--gid", type=int, required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--home", required=True)
    parser.add_argument("--daemon-socket", required=True)
    parser.add_argument("--import", dest="imports", action="append", default=[])
    return parser.parse_args(argv)


def import_modules(names: list[str]) -> None:
    for name in names:
        importlib.import_module(name)


def register_ops() -> None:
    register_operations(register)


# ============================
# Entry point
# ============================


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    assert_dropped(args.uid, args.gid)
    register_ops()
    import_modules(args.imports)
    ctx = WorkerContext(args.name, args.home, Path(args.daemon_socket))
    serve(ctx, socket.socket(fileno=args.fd))
    return 0


if __name__ == "__main__":
    sys.exit(main())
