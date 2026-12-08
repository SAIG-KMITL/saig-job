import asyncio
import json
import os
import re
import time
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from saig_job.web.pty import MAX_SHELLS_PER_USER, ShellLimitError, spawn_shell
from saig_job.web.ws import terminal

# ============================
# Config
# ============================

READ_TIMEOUT_S = 5.0
PID_GONE_TIMEOUT_S = 5.0
ECHO_CMD = b"echo hello-$((6*7))\n"
ECHO_OUT = b"hello-42"
ORIGIN = "http://testserver"
BAD_ORIGIN = "http://evil.example"

# ============================
# Helpers
# ============================


def fake_user(tmp_path) -> SimpleNamespace:
    return SimpleNamespace(
        pw_name="tester",
        pw_uid=os.getuid(),
        pw_gid=os.getgid(),
        pw_dir=str(tmp_path),
        pw_shell="/bin/sh",
    )


def make_app(user: SimpleNamespace, session_present: bool = True) -> FastAPI:
    app = FastAPI()
    app.include_router(terminal.router)
    session = SimpleNamespace(user=user) if session_present else None
    app.dependency_overrides[terminal.current_session] = lambda: session
    app.dependency_overrides[terminal.drop_privileges_enabled] = lambda: False
    return app


async def read_until(shell, pattern: bytes) -> re.Match[bytes]:
    buf = b""
    deadline = time.monotonic() + READ_TIMEOUT_S
    while not (match := re.search(pattern, buf)):
        remaining = deadline - time.monotonic()
        buf += await asyncio.wait_for(shell.read(), remaining)
    return match


def ws_read_until(ws, pattern: bytes) -> re.Match[bytes]:
    buf = b""
    while not (match := re.search(pattern, buf)):
        buf += ws.receive().get("bytes") or b""
    return match


def pid_gone(pid: int) -> bool:
    try:
        with open(f"/proc/{pid}/stat") as stat:
            return stat.read().split(")")[-1].split()[0] == "Z"
    except FileNotFoundError:
        return True


# ============================
# Shell process
# ============================


def test_shell_echo_roundtrip(tmp_path):
    async def scenario():
        shell = spawn_shell(fake_user(tmp_path), drop_privileges=False, cols=80, rows=24)
        try:
            shell.write(ECHO_CMD)
            await read_until(shell, ECHO_OUT)
        finally:
            await shell.close()

    asyncio.run(scenario())


def test_shell_resize_changes_stty_size(tmp_path):
    async def scenario():
        shell = spawn_shell(fake_user(tmp_path), drop_privileges=False, cols=100, rows=30)
        try:
            shell.write(b"stty size\n")
            await read_until(shell, b"30 100")
            shell.resize(120, 40)
            shell.write(b"stty size\n")
            await read_until(shell, b"40 120")
        finally:
            await shell.close()

    asyncio.run(scenario())


def test_close_kills_shell_and_its_children(tmp_path):
    async def scenario():
        shell = spawn_shell(fake_user(tmp_path), drop_privileges=False, cols=80, rows=24)
        shell.write(b"sleep 1000 & echo child=$!\n")
        match = await read_until(shell, rb"child=(\d+)\r?\n")
        child_pid = int(match.group(1))
        await shell.close()
        return shell.pid, child_pid

    shell_pid, child_pid = asyncio.run(scenario())
    deadline = time.monotonic() + PID_GONE_TIMEOUT_S
    while not (pid_gone(shell_pid) and pid_gone(child_pid)):
        assert time.monotonic() < deadline, "shell or its child still running after close"
        time.sleep(0.05)


def test_shell_limit_per_user_refuses_extra(tmp_path):
    async def scenario():
        user = fake_user(tmp_path)
        shells = [
            spawn_shell(user, drop_privileges=False, cols=80, rows=24)
            for _ in range(MAX_SHELLS_PER_USER)
        ]
        try:
            with pytest.raises(ShellLimitError):
                spawn_shell(user, drop_privileges=False, cols=80, rows=24)
        finally:
            for shell in shells:
                await shell.close()

    asyncio.run(scenario())


# ============================
# WebSocket endpoint
# ============================


def test_ws_echo_roundtrip(tmp_path):
    client = TestClient(make_app(fake_user(tmp_path)))
    with client.websocket_connect("/ws/terminal", headers={"origin": ORIGIN}) as ws:
        ws.send_json({"type": "input", "data": ECHO_CMD.decode()})
        ws_read_until(ws, ECHO_OUT)


def test_ws_query_size_and_resize_message(tmp_path):
    client = TestClient(make_app(fake_user(tmp_path)))
    with client.websocket_connect(
        "/ws/terminal?cols=100&rows=30", headers={"origin": ORIGIN}
    ) as ws:
        ws.send_json({"type": "input", "data": "stty size\n"})
        ws_read_until(ws, b"30 100")
        ws.send_json({"type": "resize", "cols": 120, "rows": 40})
        ws.send_json({"type": "input", "data": "stty size\n"})
        ws_read_until(ws, b"40 120")


def test_ws_exit_message_carries_code(tmp_path):
    client = TestClient(make_app(fake_user(tmp_path)))
    with client.websocket_connect("/ws/terminal", headers={"origin": ORIGIN}) as ws:
        ws.send_json({"type": "input", "data": "exit 3\n"})
        frame = ws.receive()
        while not frame.get("text"):
            frame = ws.receive()
        assert json.loads(frame["text"]) == {"type": "exit", "code": 3}


def close_code_of(ws) -> int:
    frame = ws.receive()
    assert frame["type"] == "websocket.close"
    return frame["code"]


def test_ws_bad_origin_closes_4403(tmp_path):
    client = TestClient(make_app(fake_user(tmp_path)))
    with client.websocket_connect("/ws/terminal", headers={"origin": BAD_ORIGIN}) as ws:
        assert close_code_of(ws) == 4403


def test_ws_no_session_closes_4401(tmp_path):
    client = TestClient(make_app(fake_user(tmp_path), session_present=False))
    with client.websocket_connect("/ws/terminal", headers={"origin": ORIGIN}) as ws:
        assert close_code_of(ws) == 4401
