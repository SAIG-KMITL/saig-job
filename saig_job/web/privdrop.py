from __future__ import annotations

import asyncio
import json
import os
import pwd
import socket
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from saig_job.accounts.identity import Identity, identity_for
from saig_job.core.log import get_logger
from saig_job.daemon.client import DaemonDown
from saig_job.daemon.client import request as daemon_request
from saig_job.web.errors import api_error
from saig_job.web.pty import PATH_VALUE

# ============================
# Config
# ============================

CALL_TIMEOUT_S = 30.0
# Below CALL_TIMEOUT_S so a dead daemon is reported as an error, not as a worker timeout.
DAEMON_TIMEOUT_S = 20.0
READ_LIMIT_BYTES = 64 * 1024 * 1024
UMASK = 0o022
WORKER_MODULE = "saig_job.web.worker"
BAD_REQUEST = "bad_request"
INTERNAL = "internal"
DAEMON_DOWN = "daemon_down"
DAEMON_METHOD = "daemon.request"
TIMEOUT_TEXT = "call {method} took longer than {timeout} s"
DIED_TEXT = "worker process ended during {method}"
OUT_OF_ORDER_TEXT = "worker answered out of order during {method}"

log = get_logger("web.worker")

# ============================
# Types
# ============================


@dataclass(frozen=True)
class WorkerContext:
    name: str
    home: str
    daemon_socket: Path


# ============================
# State
# ============================

METHODS: dict[str, Callable[..., Any]] = {}

# ============================
# Helpers
# ============================


def register(name: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    def wrap(fn: Callable[..., Any]) -> Callable[..., Any]:
        METHODS[name] = fn
        return fn

    return wrap


def encode(message: dict[str, Any]) -> bytes:
    return json.dumps(message, default=str).encode() + b"\n"


def ok_reply(req_id: Any, result: Any) -> dict[str, Any]:
    return {"id": req_id, "ok": True, "result": result}


def error_reply(req_id: Any, code: str, message: str) -> dict[str, Any]:
    return {"id": req_id, "ok": False, "error": {"code": code, "message": message}}


def failure_reply(req_id: Any, method: Any, err: Exception) -> dict[str, Any]:
    code = getattr(err, "code", None)
    message = getattr(err, "message", None)
    if code and message is not None:
        return error_reply(req_id, code, message)
    log.exception("method %s failed", method)
    return error_reply(req_id, INTERNAL, str(err))


def handle_line(ctx: WorkerContext, line: bytes) -> dict[str, Any]:
    try:
        req = json.loads(line)
    except ValueError:
        return error_reply(None, BAD_REQUEST, "request is not JSON")
    req_id = req.get("id")
    method = req.get("method")
    try:
        fn = METHODS.get(method)
        if fn is None:
            raise api_error(BAD_REQUEST, f"unknown method {method!r}")
        return ok_reply(req_id, fn(ctx, **(req.get("params") or {})))
    except Exception as err:
        return failure_reply(req_id, method, err)


def serve(ctx: WorkerContext, sock: socket.socket) -> None:
    with sock.makefile("rb") as reader:
        for line in reader:
            sock.sendall(encode(handle_line(ctx, line)))


def worker_env(identity: Identity) -> dict[str, str]:
    env = {"PATH": PATH_VALUE, "HOME": identity.home, "USER": identity.name}
    lang = os.environ.get("LANG")
    if lang:
        env["LANG"] = lang
    return env


def worker_argv(identity: Identity, daemon_socket: Path, fd: int, extra_modules: tuple[str, ...]) -> list[str]:
    imports = [arg for name in extra_modules for arg in ("--import", name)]
    return [
        sys.executable,
        "-m",
        WORKER_MODULE,
        "--fd",
        str(fd),
        "--uid",
        str(identity.uid),
        "--gid",
        str(identity.gid),
        "--name",
        identity.name,
        "--home",
        identity.home,
        "--daemon-socket",
        str(daemon_socket),
        *imports,
    ]


# ============================
# Daemon method
# ============================


@register(DAEMON_METHOD)
def daemon_call(ctx: WorkerContext, req: dict[str, Any]) -> dict[str, Any]:
    try:
        return daemon_request(ctx.daemon_socket, req, timeout=DAEMON_TIMEOUT_S)
    except DaemonDown as err:
        raise api_error(DAEMON_DOWN, str(err)) from err


# ============================
# Parent side
# ============================


class UserWorker:
    def __init__(self, identity: Identity, daemon_socket: Path, drop_privileges: bool, extra_modules: tuple[str, ...]):
        self._identity = identity
        self._daemon_socket = daemon_socket
        self._drop_privileges = drop_privileges
        self._extra_modules = extra_modules
        self._lock = asyncio.Lock()
        self._proc: subprocess.Popen[bytes] | None = None
        self._sock: socket.socket | None = None
        self._reader: asyncio.StreamReader | None = None
        self._writer: asyncio.StreamWriter | None = None
        self._next_id = 0

    @classmethod
    def start(
        cls,
        user: pwd.struct_passwd,
        *,
        daemon_socket: Path,
        drop_privileges: bool = True,
        extra_modules: tuple[str, ...] = (),
    ) -> UserWorker:
        worker = cls(identity_for(user), daemon_socket, drop_privileges, extra_modules)
        worker._spawn()
        return worker

    async def call(self, method: str, **params: Any) -> Any:
        async with self._lock:
            self._ensure_running()
            try:
                return await asyncio.wait_for(self._roundtrip(method, params), CALL_TIMEOUT_S)
            except TimeoutError as err:
                self.close()
                raise api_error(DAEMON_DOWN, TIMEOUT_TEXT.format(method=method, timeout=CALL_TIMEOUT_S)) from err

    def close(self) -> None:
        self._reset()

    def _spawn(self) -> None:
        parent_sock, child_sock = socket.socketpair()
        try:
            self._proc = subprocess.Popen(
                worker_argv(self._identity, self._daemon_socket, child_sock.fileno(), self._extra_modules),
                pass_fds=(child_sock.fileno(),),
                close_fds=True,
                start_new_session=True,
                stdin=subprocess.DEVNULL,
                cwd=self._identity.home,
                env=worker_env(self._identity),
                umask=UMASK,
                **self._drop_options(),
            )
        finally:
            child_sock.close()
        self._sock = parent_sock

    def _drop_options(self) -> dict[str, Any]:
        if not self._drop_privileges:
            return {}
        return {
            "user": self._identity.uid,
            "group": self._identity.gid,
            "extra_groups": list(self._identity.groups),
        }

    def _is_alive(self) -> bool:
        return self._proc is not None and self._proc.poll() is None

    def _ensure_running(self) -> None:
        if not self._is_alive():
            self._reset()
            self._spawn()

    def _reset(self) -> None:
        if self._writer is not None:
            self._writer.close()
        elif self._sock is not None:
            self._sock.close()
        if self._proc is not None:
            self._proc.kill()
            self._proc.wait()
        self._proc = None
        self._sock = None
        self._reader = None
        self._writer = None

    async def _streams(self) -> tuple[asyncio.StreamReader, asyncio.StreamWriter]:
        if self._writer is None:
            self._reader, self._writer = await asyncio.open_unix_connection(sock=self._sock, limit=READ_LIMIT_BYTES)
        return self._reader, self._writer

    async def _roundtrip(self, method: str, params: dict[str, Any]) -> Any:
        reader, writer = await self._streams()
        self._next_id += 1
        req_id = self._next_id
        try:
            writer.write(encode({"id": req_id, "method": method, "params": params}))
            await writer.drain()
            line = await reader.readline()
        except (ConnectionError, ValueError) as err:
            self._reset()
            raise api_error(INTERNAL, DIED_TEXT.format(method=method)) from err
        if not line:
            self._reset()
            raise api_error(INTERNAL, DIED_TEXT.format(method=method))
        reply = json.loads(line)
        if reply.get("id") != req_id:
            self._reset()
            raise api_error(INTERNAL, OUT_OF_ORDER_TEXT.format(method=method))
        if reply.get("ok"):
            return reply.get("result")
        error = reply.get("error") or {}
        raise api_error(error.get("code", INTERNAL), error.get("message", ""))
