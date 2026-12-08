from __future__ import annotations

import asyncio
from typing import Any

from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect

from saig_job.core.log import get_logger
from saig_job.daemon.protocol import TERMINAL_STATUSES
from saig_job.web.deps import Daemon, get_daemon
from saig_job.web.errors import ApiError
from saig_job.web.security import same_origin

# ============================
# Config
# ============================

LOG = get_logger("web.logs")
POLL_INTERVAL_S = 1.0
CLOSE_POLICY_VIOLATION = 1008
CLOSE_BAD_ORIGIN = 4403
START_OFFSET = 0

# ============================
# Helpers
# ============================


async def send_end(websocket: WebSocket, daemon: Daemon, job_id: int) -> None:
    job = (await daemon.call("job", id=job_id))["job"]
    await websocket.send_json({"type": "end", "status": job["status"], "exit_code": job.get("exit_code")})


async def send_chunk(websocket: WebSocket, text: str, offset: int) -> None:
    if text:
        await websocket.send_json({"type": "chunk", "text": text, "offset": offset})


# ============================
# Main logic
# ============================


async def follow_log(websocket: WebSocket, daemon: Daemon, job_id: int, offset: int) -> None:
    while True:
        reply: dict[str, Any] = await daemon.call("logs", id=job_id, offset=offset)
        offset = reply["offset"]
        await send_chunk(websocket, reply["data"], offset)
        if reply["status"] in TERMINAL_STATUSES:
            await send_end(websocket, daemon, job_id)
            return
        await asyncio.sleep(POLL_INTERVAL_S)


# ============================
# Entry point
# ============================

router = APIRouter()


@router.websocket("/ws/logs/{job_id}")
async def logs_socket(
    websocket: WebSocket,
    job_id: int,
    offset: int = Query(default=START_OFFSET, ge=0),
    daemon: Daemon = Depends(get_daemon),
) -> None:
    await websocket.accept()
    if not same_origin(websocket):
        await websocket.close(CLOSE_BAD_ORIGIN)
        return
    try:
        await follow_log(websocket, daemon, job_id, offset)
        await websocket.close()
    except ApiError as err:
        await websocket.close(code=CLOSE_POLICY_VIOLATION, reason=err.message)
    except WebSocketDisconnect:
        LOG.info("log follower for job %d disconnected", job_id)
