import asyncio
import json
import os
import pwd
import socket
import threading
from pathlib import Path

import pytest

import saig_job.web.privdrop as privdrop
from saig_job.web.errors import ApiError
from saig_job.web.privdrop import UserWorker


PROBE_MODULE = "probe_methods"
PROBE_SOURCE = """
import os
import time

from saig_job.web.privdrop import register


class Boom(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


@register("test.echo")
def echo(ctx, value):
    return {"value": value, "uid": os.getuid(), "cwd": os.getcwd(), "pid": os.getpid()}


@register("test.sleep")
def sleep_for(ctx, seconds):
    time.sleep(seconds)
    return "awake"


@register("test.die")
def die(ctx):
    os._exit(3)


@register("test.boom")
def boom(ctx):
    raise Boom("not_found", "no such thing")


@register("test.crash")
def crash(ctx):
    raise RuntimeError("plain failure")
"""


def fake_user(home: Path):
    current = pwd.getpwuid(os.getuid())
    return pwd.struct_passwd((current.pw_name, "x", current.pw_uid, current.pw_gid, "", str(home), "/bin/sh"))


def start_worker(tmp_path, socket_name="daemon.sock"):
    # The worker is a fresh interpreter, so test methods must come from a module it can import.
    (tmp_path / f"{PROBE_MODULE}.py").write_text(PROBE_SOURCE)
    return UserWorker.start(
        fake_user(tmp_path),
        daemon_socket=tmp_path / socket_name,
        drop_privileges=False,
        extra_modules=(PROBE_MODULE,),
    )


def run_closing(worker, coro):
    async def main():
        try:
            return await coro
        finally:
            worker.close()

    return asyncio.run(main())


def test_roundtrip_runs_in_child_with_user_cwd(tmp_path):
    worker = start_worker(tmp_path)

    async def go():
        return await worker.call("test.echo", value=[1, "two"])

    result = run_closing(worker, go())

    assert result["value"] == [1, "two"]
    assert result["uid"] == os.getuid()
    assert Path(result["cwd"]) == tmp_path.resolve()
    assert result["pid"] != os.getpid()


def test_unknown_method_is_bad_request(tmp_path):
    worker = start_worker(tmp_path)

    with pytest.raises(ApiError) as info:
        run_closing(worker, worker.call("test.nope"))

    assert info.value.status == 400
    assert info.value.code == "bad_request"


def test_error_with_code_and_message_maps_to_api_error(tmp_path):
    worker = start_worker(tmp_path)

    with pytest.raises(ApiError) as info:
        run_closing(worker, worker.call("test.boom"))

    assert (info.value.status, info.value.code, info.value.message) == (404, "not_found", "no such thing")


def test_plain_exception_becomes_internal_error(tmp_path):
    worker = start_worker(tmp_path)

    with pytest.raises(ApiError) as info:
        run_closing(worker, worker.call("test.crash"))

    assert (info.value.status, info.value.code) == (500, "internal")
    assert "plain failure" in info.value.message


def test_timeout_raises_then_next_call_restarts_worker(tmp_path, monkeypatch):
    monkeypatch.setattr(privdrop, "CALL_TIMEOUT_S", 0.3)
    worker = start_worker(tmp_path)

    async def go():
        first = await worker.call("test.echo", value=1)
        with pytest.raises(ApiError) as info:
            await worker.call("test.sleep", seconds=5)
        second = await worker.call("test.echo", value=2)
        return first, info.value, second

    first, timeout_err, second = run_closing(worker, go())

    assert timeout_err.status == 502
    assert timeout_err.code == "daemon_down"
    assert second["value"] == 2
    assert second["pid"] != first["pid"]


def test_dead_worker_raises_then_restarts_on_next_call(tmp_path):
    worker = start_worker(tmp_path)

    async def go():
        first = await worker.call("test.echo", value=1)
        with pytest.raises(ApiError) as info:
            await worker.call("test.die")
        second = await worker.call("test.echo", value=2)
        return first, info.value, second

    first, died, second = run_closing(worker, go())

    assert died.code == "internal"
    assert second["pid"] != first["pid"]


def test_daemon_request_roundtrip_through_socket(tmp_path):
    sock_path = tmp_path / "daemon.sock"
    server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    server.bind(str(sock_path))
    server.listen(1)
    seen = []

    def serve_once():
        conn, _ = server.accept()
        with conn, conn.makefile("rb") as reader:
            seen.append(json.loads(reader.readline()))
            conn.sendall(json.dumps({"ok": True, "jobs": []}).encode() + b"\n")

    thread = threading.Thread(target=serve_once)
    worker = start_worker(tmp_path, socket_name="daemon.sock")
    thread.start()

    reply = run_closing(worker, worker.call("daemon.request", req={"op": "status", "all": False}))
    thread.join()
    server.close()

    assert reply == {"ok": True, "jobs": []}
    assert seen == [{"op": "status", "all": False}]


def test_daemon_down_is_daemon_down_error(tmp_path):
    worker = start_worker(tmp_path, socket_name="missing.sock")

    with pytest.raises(ApiError) as info:
        run_closing(worker, worker.call("daemon.request", req={"op": "status"}))

    assert info.value.status == 502
    assert info.value.code == "daemon_down"


def test_worker_is_fresh_process_with_only_std_fds_and_its_socket(tmp_path):
    worker = start_worker(tmp_path)

    async def go():
        pid = (await worker.call("test.echo", value=0))["pid"]
        return {int(name): os.readlink(f"/proc/{pid}/fd/{name}") for name in os.listdir(f"/proc/{pid}/fd")}

    fds = run_closing(worker, go())

    extra = {num: target for num, target in fds.items() if num > 2}
    assert {0, 1, 2} <= set(fds)
    # The child may open its own files (random seeds /dev/urandom); only sockets and pipes could leak in.
    channels = [target for target in extra.values() if target.startswith(("socket:", "pipe:"))]
    assert len(channels) == 1
    assert channels[0].startswith("socket:")
