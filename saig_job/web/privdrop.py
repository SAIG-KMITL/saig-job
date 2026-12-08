from __future__ import annotations

import asyncio
import json
import os
import pwd
import signal
import socket
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from saig_job.core.log import get_logger
from saig_job.daemon.client import DaemonDown
from saig_job.daemon.client import request as daemon_request
from saig_job.web.errors import api_error

# ============================
# Config
# ============================

CALL_TIMEOUT_S = 30.0
# Below CALL_TIMEOUT_S so a dead daemon is reported as an error, not as a worker timeout.
DAEMON_TIMEOUT_S = 20.0
READ_LIMIT_BYTES = 64 * 1024 * 1024
UMASK = 0o022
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
    user: pwd.struct_passwd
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


def drop_to_user(user: pwd.struct_passwd) -> None:
    os.initgroups(user.pw_name, user.pw_gid)
    os.setgid(user.pw_gid)
    os.setuid(user.pw_uid)


def serve(ctx: WorkerContext, sock: socket.socket) -> None:
    with sock.makefile("rb") as reader:
        for line in reader:
            sock.sendall(encode(handle_line(ctx, line)))


def child_main(ctx: WorkerContext, drop_privileges: bool, parent_sock: socket.socket, child_sock: socket.socket) -> None:
    code = 1
    try:
        parent_sock.close()
        if drop_privileges:
            drop_to_user(ctx.user)
        os.chdir(ctx.user.pw_dir)
        os.umask(UMASK)
        serve(ctx, child_sock)
        code = 0
    finally:
        os._exit(code)


def terminate(pid: int) -> None:
    try:
        os.kill(pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    try:
        os.waitpid(pid, 0)
    except ChildProcessError:
        pass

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
    def __init__(self, user: pwd.struct_passwd, daemon_socket: Path, drop_privileges: bool):
        self._ctx = WorkerContext(user, daemon_socket)
        self._drop_privileges = drop_privileges
        self._lock = asyncio.Lock()
        self._pid: int | None = None
        self._sock: socket.socket | None = None
        self._reader: asyncio.StreamReader | None = None
        self._writer: asyncio.StreamWriter | None = None
        self._next_id = 0

    @classmethod
    def start(cls, user: pwd.struct_passwd, *, daemon_socket: Path, drop_privileges: bool = True) -> UserWorker:
        worker = cls(user, daemon_socket, drop_privileges)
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
        pid = os.fork()
        if pid == 0:
            child_main(self._ctx, self._drop_privileges, parent_sock, child_sock)
        child_sock.close()
        self._pid = pid
        self._sock = parent_sock

    def _is_alive(self) -> bool:
        if self._pid is None:
            return False
        try:
            done, _ = os.waitpid(self._pid, os.WNOHANG)
        except ChildProcessError:
            return False
        return done == 0

    def _ensure_running(self) -> None:
        if not self._is_alive():
            self._reset()
            self._spawn()

    def _reset(self) -> None:
        if self._writer is not None:
            self._writer.close()
        elif self._sock is not None:
            self._sock.close()
        if self._pid is not None:
            terminate(self._pid)
        self._pid = None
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
