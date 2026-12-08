from __future__ import annotations

import argparse
import asyncio
import importlib
import pwd
from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager
from pathlib import Path
from types import ModuleType
from typing import Callable

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, Response

from saig_job.core.config import Config, config_path, load_config
from saig_job.core.log import get_logger
from saig_job.web.auth import router as auth_router
from saig_job.web.errors import api_error, install_error_handlers
from saig_job.web.privdrop import UserWorker
from saig_job.web.session import LoginLimiter, Session, SessionStore

# ============================
# Config
# ============================

API_ROUTER_MODULES = (
    "saig_job.web.api.jobs",
    "saig_job.web.api.gpu",
    "saig_job.web.api.admin",
    "saig_job.web.api.files",
    "saig_job.web.ws.logs",
    "saig_job.web.ws.terminal",
)
STATIC_DIR = Path(__file__).parent / "static"
INDEX_FILE = "index.html"
SPA_EXCLUDED_ROOTS = frozenset({"api", "ws"})
SWEEP_INTERVAL_S = 60
CONTENT_SECURITY_POLICY = "default-src 'self'; connect-src 'self' ws: wss:"
SECURITY_HEADERS = {
    "Content-Security-Policy": CONTENT_SECURITY_POLICY,
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
}
DESCRIPTION = "saig-job web UI"
NO_ENDPOINT_TEXT = "no such endpoint"

log = get_logger("web")

# ============================
# Helpers
# ============================


def import_optional(name: str) -> ModuleType | None:
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError as err:
        if name == err.name or name.startswith(f"{err.name}."):
            return None
        raise


def include_optional_routers(app: FastAPI, names: Sequence[str]) -> None:
    for name in names:
        module = import_optional(name)
        if module is not None:
            app.include_router(module.router)


def add_security_headers(app: FastAPI) -> None:
    @app.middleware("http")
    async def apply_headers(request: Request, call_next: Callable[[Request], Response]) -> Response:
        response = await call_next(request)
        response.headers.update(SECURITY_HEADERS)
        return response


def spa_file(root: Path, full_path: str) -> FileResponse:
    if full_path.split("/", 1)[0] in SPA_EXCLUDED_ROOTS:
        raise api_error("not_found", NO_ENDPOINT_TEXT)
    candidate = (root / full_path).resolve()
    if full_path and candidate.is_file() and candidate.is_relative_to(root.resolve()):
        return FileResponse(candidate)
    return FileResponse(root / INDEX_FILE)


def mount_spa(app: FastAPI, root: Path) -> None:
    if not root.is_dir():
        return

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str) -> FileResponse:
        return spa_file(root, full_path)


def default_worker_factory(cfg: Config) -> Callable[[pwd.struct_passwd], UserWorker]:
    def factory(pw: pwd.struct_passwd) -> UserWorker:
        return UserWorker.start(pw, daemon_socket=cfg.socket_path)

    return factory

# ============================
# Main logic
# ============================


async def sweep_forever(store: SessionStore) -> None:
    while True:
        await asyncio.sleep(SWEEP_INTERVAL_S)
        expired = store.sweep()
        if expired:
            log.info("expired %d idle or old session(s)", expired)


def create_app(cfg: Config, *, store: SessionStore | None = None, worker_factory: Callable | None = None) -> FastAPI:
    workers: dict[str, UserWorker] = {}
    make_worker = worker_factory or default_worker_factory(cfg)

    def close_worker(session: Session) -> None:
        worker = workers.pop(session.id, None)
        if worker is not None:
            worker.close()

    sessions = store or SessionStore(cfg.web)
    sessions.on_close = close_worker

    def worker_for(session: Session) -> UserWorker:
        worker = workers.get(session.id)
        if worker is None:
            worker = make_worker(session.user.pw)
            workers[session.id] = worker
        return worker

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        sweeper = asyncio.create_task(sweep_forever(sessions))
        try:
            yield
        finally:
            sweeper.cancel()
            for worker in list(workers.values()):
                worker.close()
            workers.clear()

    app = FastAPI(
        title=DESCRIPTION,
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.state.cfg = cfg
    app.state.sessions = sessions
    app.state.limiter = LoginLimiter(cfg.web.login_max_fails, cfg.web.login_window_s)
    app.state.workers = workers
    app.state.worker_for = worker_for

    include_optional_routers(app, API_ROUTER_MODULES)
    install_error_handlers(app)
    app.include_router(auth_router)
    add_security_headers(app)
    mount_spa(app, STATIC_DIR)
    return app

# ============================
# Entry point
# ============================


def parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="saig-jobw", description=DESCRIPTION)
    parser.add_argument("--config", type=Path, default=None, help="config file (default: same as saig-job)")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> None:
    args = parse_args(argv)
    cfg = load_config(config_path(args.config))
    app = create_app(cfg)
    uvicorn.run(
        app,
        host=cfg.web.bind,
        port=cfg.web.port,
        ssl_certfile=str(cfg.web.tls_cert),
        ssl_keyfile=str(cfg.web.tls_key),
    )


if __name__ == "__main__":
    main()
