from __future__ import annotations

import asyncio
from typing import Any

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect

from saig_job.core.log import get_logger
from saig_job.daemon.protocol import TERMINAL_STATUSES
from saig_job.web.deps import Daemon, get_daemon
from saig_job.web.errors import ApiError

# ============================
# Config
# ============================

LOG = get_logger("web.logs")
POLL_INTERVAL_S = 1.0
CLOSE_POLICY_VIOLATION = 1008

# ============================
# Helpers
# ============================


async def send_end(websocket: WebSocket, daemon: Daemon, job_id: int) -> None:
    job = (await daemon.call("job", id=job_id))["job"]
    await websocket.send_json({"type": "end", "status": job["status"], "exit_code": job.get("exit_code")})


async def send_chunk(websocket: WebSocket, text: str) -> None:
    if text:
        await websocket.send_json({"type": "chunk", "text": text})


# ============================
# Main logic
# ============================


async def follow_log(websocket: WebSocket, daemon: Daemon, job_id: int) -> None:
    offset = 0
    while True:
        reply: dict[str, Any] = await daemon.call("logs", id=job_id, offset=offset)
        await send_chunk(websocket, reply["data"])
        offset = reply["offset"]
        if reply["status"] in TERMINAL_STATUSES:
            await send_end(websocket, daemon, job_id)
            return
        await asyncio.sleep(POLL_INTERVAL_S)


# ============================
# Entry point
# ============================

router = APIRouter()


@router.websocket("/ws/logs/{job_id}")
async def logs_socket(websocket: WebSocket, job_id: int, daemon: Daemon = Depends(get_daemon)) -> None:
    await websocket.accept()
    try:
        await follow_log(websocket, daemon, job_id)
        await websocket.close()
    except ApiError as err:
        await websocket.close(code=CLOSE_POLICY_VIOLATION, reason=err.message)
    except WebSocketDisconnect:
        LOG.info("log follower for job %d disconnected", job_id)
