import asyncio
import json
from collections.abc import Callable, Coroutine
from contextlib import suppress
from functools import partial
from typing import Any

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect

from saig_job.core.log import get_logger
from saig_job.web.auth import current_session
from saig_job.web.pty import ShellLimitError, ShellProcess, spawn_shell
from saig_job.web.security import same_origin
from saig_job.web.session import registered_closer

# ============================
# Config
# ============================

CLOSE_UNAUTHENTICATED = 4401
CLOSE_BAD_ORIGIN = 4403
CLOSE_TRY_LATER = 1013
MIN_SIZE = 10
MAX_SIZE = 500
DEFAULT_COLS = 80
DEFAULT_ROWS = 24

logger = get_logger("terminal")

router = APIRouter()

# ============================
# Helpers
# ============================


def clamp_size(value: int) -> int:
    return max(MIN_SIZE, min(MAX_SIZE, value))


def as_size(value: Any, default: int) -> int:
    if isinstance(value, int):
        return clamp_size(value)
    return default


def parse_message(text: str) -> dict[str, Any] | None:
    try:
        message = json.loads(text)
    except json.JSONDecodeError:
        return None
    return message if isinstance(message, dict) else None


def end_on_loop(loop: asyncio.AbstractEventLoop, end: Callable[[], Coroutine[Any, Any, None]]) -> Callable[[], None]:
    def close_now() -> None:
        asyncio.run_coroutine_threadsafe(end(), loop)

    return close_now


async def end_terminal(websocket: WebSocket, shell: ShellProcess) -> None:
    await shell.close()
    with suppress(RuntimeError, WebSocketDisconnect):
        await websocket.close(CLOSE_UNAUTHENTICATED)


def apply_client_message(shell: ShellProcess, message: dict[str, Any] | None) -> None:
    if message is None:
        return
    match message.get("type"):
        case "input":
            shell.write(str(message.get("data", "")).encode())
        case "resize":
            cols = as_size(message.get("cols"), DEFAULT_COLS)
            rows = as_size(message.get("rows"), DEFAULT_ROWS)
            shell.resize(cols, rows)


# ============================
# Main logic
# ============================


async def pump_output(websocket: WebSocket, shell: ShellProcess) -> None:
    while chunk := await shell.read():
        await websocket.send_bytes(chunk)
    code = await shell.wait()
    await websocket.send_json({"type": "exit", "code": code})
    await websocket.close()


async def read_client_messages(websocket: WebSocket, shell: ShellProcess) -> None:
    while (frame := await websocket.receive())["type"] != "websocket.disconnect":
        apply_client_message(shell, parse_message(frame.get("text") or ""))


async def run_session(websocket: WebSocket, shell: ShellProcess) -> None:
    tasks = {
        asyncio.create_task(pump_output(websocket, shell)),
        asyncio.create_task(read_client_messages(websocket, shell)),
    }
    _, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    for task in pending:
        task.cancel()
    results = await asyncio.gather(*tasks, return_exceptions=True)
    for result in results:
        if isinstance(result, Exception):
            logger.debug("terminal task ended: %s", result)


# ============================
# WebSocket endpoint
# ============================


@router.websocket("/ws/terminal")
async def terminal_socket(
    websocket: WebSocket,
    session: Any = Depends(current_session),
    cols: int = DEFAULT_COLS,
    rows: int = DEFAULT_ROWS,
) -> None:
    await websocket.accept()
    if session is None:
        await websocket.close(CLOSE_UNAUTHENTICATED)
        return
    if not same_origin(websocket):
        await websocket.close(CLOSE_BAD_ORIGIN)
        return
    try:
        shell = spawn_shell(
            session.user.pw,
            drop_privileges=websocket.app.state.drop_privileges,
            cols=clamp_size(cols),
            rows=clamp_size(rows),
        )
    except ShellLimitError as exc:
        await websocket.close(CLOSE_TRY_LATER, reason=str(exc))
        return
    logger.info("shell opened pid=%d user=%s", shell.pid, session.user.name)
    close_on_session_end = end_on_loop(asyncio.get_running_loop(), partial(end_terminal, websocket, shell))
    try:
        with registered_closer(session, close_on_session_end):
            await run_session(websocket, shell)
    finally:
        await shell.close()
