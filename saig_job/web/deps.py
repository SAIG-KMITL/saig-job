from __future__ import annotations

from typing import Any

from fastapi import Depends
from starlette.requests import HTTPConnection

from saig_job.daemon.client import DaemonDown
from saig_job.web.auth import current_session, require_csrf
from saig_job.web.errors import ApiError

# ============================
# Config
# ============================

WORKER_METHOD = "daemon.request"
NO_JOB_TEXT = "There is no job"
NO_ERROR_TEXT = "The job daemon failed without a message."
DAEMON_DOWN_TEXT = "The job daemon is not reachable. Try again in a moment."

# ============================
# Helpers
# ============================


CSRF_CHECK = [Depends(require_csrf)]


def daemon_error(message: str) -> ApiError:
    if NO_JOB_TEXT in message:
        return ApiError(404, "not_found", message)
    return ApiError(400, "bad_request", message)


def without_ok(reply: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in reply.items() if key != "ok"}


# ============================
# Main logic
# ============================


class Daemon:
    def __init__(self, worker: Any) -> None:
        self._worker = worker

    async def call(self, op: str, **fields: Any) -> dict[str, Any]:
        reply = await self._send({"op": op, **fields})
        if not reply.get("ok"):
            raise daemon_error(reply.get("error") or NO_ERROR_TEXT)
        return without_ok(reply)

    async def _send(self, req: dict[str, Any]) -> dict[str, Any]:
        try:
            return await self._worker.call(WORKER_METHOD, req=req)
        except DaemonDown as err:
            raise ApiError(502, "daemon_down", DAEMON_DOWN_TEXT) from err


def get_daemon(connection: HTTPConnection, session: Any = Depends(current_session)) -> Daemon:
    return Daemon(connection.app.state.worker_for(session))
