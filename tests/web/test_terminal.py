import asyncio
import json
import os
import pwd
import re
import time

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import saig_job.web.pty as pty_module
from saig_job.web.pty import MAX_SHELLS_PER_USER, ShellLimitError, spawn_shell
from saig_job.web.ws import terminal
from support import build_session, passwd_for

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


def fake_user(tmp_path) -> pwd.struct_passwd:
    return passwd_for("tester", str(tmp_path), os.getuid(), os.getgid())


def make_app(user: pwd.struct_passwd, session_present: bool = True) -> FastAPI:
    app = FastAPI()
    app.include_router(terminal.router)
    session = build_session(user) if session_present else None
    app.dependency_overrides[terminal.current_session] = lambda: session
    app.state.drop_privileges = False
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


def assert_shell_reaped(pid: int, uid: int) -> None:
    deadline = time.monotonic() + PID_GONE_TIMEOUT_S
    while pty_module._open_shells[uid]:
        assert time.monotonic() < deadline, "shell slot not released after close"
        time.sleep(0.05)
    with pytest.raises(ChildProcessError):
        os.waitpid(pid, os.WNOHANG)


def test_cancelled_close_still_reaps_and_frees_slot(tmp_path):
    async def scenario():
        shell = spawn_shell(fake_user(tmp_path), drop_privileges=False, cols=80, rows=24)
        closing = asyncio.create_task(shell.close())
        await asyncio.sleep(0)
        closing.cancel()
        with pytest.raises(asyncio.CancelledError):
            await closing
        return shell.pid

    shell_pid = asyncio.run(scenario())
    assert_shell_reaped(shell_pid, os.getuid())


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


def test_ws_abrupt_close_reaps_shell_and_frees_slot(tmp_path, monkeypatch):
    spawned = []
    real_spawn = terminal.spawn_shell

    def recording_spawn(*args, **kwargs):
        shell = real_spawn(*args, **kwargs)
        spawned.append(shell)
        return shell

    monkeypatch.setattr(terminal, "spawn_shell", recording_spawn)
    client = TestClient(make_app(fake_user(tmp_path)))
    with client.websocket_connect("/ws/terminal", headers={"origin": ORIGIN}) as ws:
        ws.send_json({"type": "input", "data": "echo ready-$((1+1))\n"})
        ws_read_until(ws, b"ready-2")

    assert_shell_reaped(spawned[0].pid, os.getuid())


def test_ws_bad_origin_closes_4403(tmp_path):
    client = TestClient(make_app(fake_user(tmp_path)))
    with client.websocket_connect("/ws/terminal", headers={"origin": BAD_ORIGIN}) as ws:
        assert close_code_of(ws) == 4403


def test_ws_no_session_closes_4401(tmp_path):
    client = TestClient(make_app(fake_user(tmp_path), session_present=False))
    with client.websocket_connect("/ws/terminal", headers={"origin": ORIGIN}) as ws:
        assert close_code_of(ws) == 4401
