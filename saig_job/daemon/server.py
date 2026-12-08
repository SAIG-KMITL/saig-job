from __future__ import annotations

import argparse
import json
import os
import socketserver
import threading
from pathlib import Path

from saig_job.accounts.users import peer_uid, username_for_uid
from saig_job.core.config import Config, config_path, load_config
from saig_job.daemon.protocol import error
from saig_job.daemon.service import LOG, TICK_INTERVAL_S, Service, tick_forever
from saig_job.gpu.gpu import make_gpu_backend
from saig_job.gpu.inference import make_inference_controller
from saig_job.jobs.store import Store
from saig_job.runtime.runner import make_runner
from saig_job.scheduling.scheduler import Scheduler

# ============================
# Config
# ============================

DB_NAME = "saig-job.db"
SOCKET_MODE = 0o666


# ============================
# Main logic
# ============================


class RequestHandler(socketserver.StreamRequestHandler):
    def handle(self) -> None:
        try:
            user = username_for_uid(peer_uid(self.request))
        except KeyError:
            reply = error("your user id has no Linux account")
        else:
            reply = self.server.service.dispatch(self.rfile.readline(), user)
        self.wfile.write(json.dumps(reply).encode() + b"\n")


class SaigJobServer(socketserver.ThreadingUnixStreamServer):
    daemon_threads = True

    def __init__(self, socket_path: Path, service: Service) -> None:
        self.service = service
        super().__init__(str(socket_path), RequestHandler)

    def server_bind(self) -> None:
        super().server_bind()
        os.chmod(self.server_address, SOCKET_MODE)


def build_service(cfg: Config) -> Service:
    store = Store(cfg.state_dir / DB_NAME)
    runner = make_runner(cfg)
    scheduler = Scheduler(cfg, store, make_gpu_backend(cfg), make_inference_controller(cfg), runner)
    return Service(cfg, store, runner, scheduler)


def serve(cfg: Config, interval_s: float = TICK_INTERVAL_S) -> None:
    cfg.state_dir.mkdir(parents=True, exist_ok=True)
    cfg.socket_path.parent.mkdir(parents=True, exist_ok=True)
    cfg.socket_path.unlink(missing_ok=True)
    service = build_service(cfg)
    server = SaigJobServer(cfg.socket_path, service)
    stop = threading.Event()
    threading.Thread(target=tick_forever, args=(service, interval_s, stop), name="scheduler", daemon=True).start()
    LOG.info("listening on %s", cfg.socket_path)
    try:
        server.serve_forever()
    finally:
        stop.set()
        server.server_close()
        cfg.socket_path.unlink(missing_ok=True)


# ============================
# Entry point
# ============================


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="saig-jobd", description="Run the saig-job daemon.")
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="config file (default: $SAIG_JOB_CONFIG or ~/.config/saig-job/config.yaml)",
    )
    args = parser.parse_args(argv)
    serve(load_config(config_path(args.config)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
