import json
import os
import pwd
import socketserver
import threading
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import saig_job.web.auth as auth
from saig_job.core.config import load_config
from saig_job.web.app import create_app

# ============================
# Config
# ============================

PASSWORD = "e2e-secret"
BASE_URL = "https://testserver"
ORIGIN = {"origin": BASE_URL}
CSRF_HEADER = "X-CSRF-Token"
SESSION_COOKIE = "saig_session"
JOB_ID = 1
JOB_NAME = "train"
SHELL_PATH = "/bin/sh"
ECHO_CMD = "echo hello-$((6*7))\n"
ECHO_OUT = b"hello-42"
EXIT_CMD = "exit 0\n"
MAX_TERMINAL_FRAMES = 50
UPLOAD_PARTS = (b"first part\n", b"second part\n")
SOCKET_NAME = "jobd.sock"

# ============================
# Types
# ============================


class FakeDaemonHandler(socketserver.StreamRequestHandler):
    def handle(self) -> None:
        req = json.loads(self.rfile.readline())
        reply = self.server.answer(req)
        self.wfile.write(json.dumps(reply).encode() + b"\n")


class FakeDaemon(socketserver.ThreadingUnixStreamServer):
    daemon_threads = True

    def answer(self, req: dict) -> dict:
        match req["op"]:
            case "status":
                return {"ok": True, "jobs": [job_row()]}
            case "submit":
                return {"ok": True, "id": JOB_ID, "name": req["spec"]["name"], "workdir": req["workdir"]}
            case "logs":
                return {"ok": True, "data": "epoch 1\n", "offset": 8, "status": "running", "log_path": ""}
            case "cancel":
                return {"ok": True}
            case other:
                return {"ok": False, "error": f"unknown op {other}"}


# ============================
# Helpers
# ============================


def job_row() -> dict:
    return {"id": JOB_ID, "owner": current_name(), "name": JOB_NAME, "status": "running", "exit_code": None}


def current_pw() -> pwd.struct_passwd:
    return pwd.getpwuid(os.getuid())


def current_name() -> str:
    return current_pw().pw_name


def login_pw() -> pwd.struct_passwd:
    pw = current_pw()
    return pwd.struct_passwd((pw.pw_name, pw.pw_passwd, pw.pw_uid, pw.pw_gid, pw.pw_gecos, pw.pw_dir, SHELL_PATH))


def write_config(tmp_path: Path, socket_path: Path) -> Path:
    path = tmp_path / "config.yaml"
    path.write_text(
        f"socket_path: {json.dumps(str(socket_path))}\njobs_root: {json.dumps(str(tmp_path))}\nadmins: []\n",
        encoding="utf-8",
    )
    return path


def csrf_headers(csrf: str) -> dict[str, str]:
    return {CSRF_HEADER: csrf}


def exit_frame(ws) -> dict:
    for _ in range(MAX_TERMINAL_FRAMES):
        frame = ws.receive()
        if frame.get("text"):
            return json.loads(frame["text"])
    raise AssertionError("terminal sent no exit frame")


def drain_until(ws, needle: bytes) -> bytes:
    seen = b""
    for _ in range(MAX_TERMINAL_FRAMES):
        seen += ws.receive_bytes()
        if needle in seen:
            return seen
    raise AssertionError(f"terminal never printed {needle!r}: {seen!r}")


# ============================
# Fixtures
# ============================


@pytest.fixture
def daemon_socket(tmp_path) -> Iterator[Path]:
    path = tmp_path / SOCKET_NAME
    server = FakeDaemon(str(path), FakeDaemonHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield path
    server.shutdown()
    server.server_close()


@pytest.fixture
def client(tmp_path, daemon_socket, monkeypatch) -> Iterator[TestClient]:
    me = current_name()
    monkeypatch.setattr(auth, "authenticate", lambda user, pw, service: user == me and pw == PASSWORD)
    monkeypatch.setattr(auth, "passwd_entry", lambda name: login_pw() if name == me else None)
    cfg = load_config(write_config(tmp_path, daemon_socket))
    app = create_app(cfg, drop_privileges=False)
    with TestClient(app, base_url=BASE_URL) as test_client:
        yield test_client


@pytest.fixture
def logged_in(client):
    reply = client.post("/api/auth/login", json={"username": current_name(), "password": PASSWORD})
    assert reply.status_code == 200
    return reply.json()["csrf"]


# ============================
# Tests
# ============================


def test_login_sets_cookie_and_returns_csrf(client, logged_in):
    assert client.cookies.get(SESSION_COOKIE)
    assert logged_in


def test_jobs_list_comes_from_daemon(client, logged_in):
    jobs = client.get("/api/jobs").json()["jobs"]
    assert [job["name"] for job in jobs] == [JOB_NAME]


def test_submit_job_with_csrf_is_accepted(client, logged_in):
    body = {"spec": {"name": JOB_NAME}, "workdir": str(current_pw().pw_dir)}
    reply = client.post("/api/jobs", json=body, headers=csrf_headers(logged_in))
    assert reply.status_code == 200
    assert reply.json()["job_id"] == JOB_ID


def test_submit_without_csrf_is_forbidden(client, logged_in):
    body = {"spec": {"name": JOB_NAME}, "workdir": str(current_pw().pw_dir)}
    reply = client.post("/api/jobs", json=body)
    assert reply.status_code == 403


def test_files_list_shows_upload_folder(client, logged_in, tmp_path):
    folder = tmp_path / current_name()
    folder.mkdir()
    (folder / "notes.txt").write_text("hi")
    reply = client.get("/api/files/list", params={"path": str(folder)})
    assert reply.status_code == 200
    assert [entry["name"] for entry in reply.json()["entries"]] == ["notes.txt"]


def test_chunked_upload_creates_file(client, logged_in, tmp_path):
    target = tmp_path / current_name() / "uploaded.txt"
    target.parent.mkdir()
    headers = csrf_headers(logged_in)
    upload_id = client.post(
        "/api/files/upload/init", json={"path": str(target), "size": sum(map(len, UPLOAD_PARTS))}, headers=headers
    ).json()["upload_id"]
    offset = 0
    for part in UPLOAD_PARTS:
        reply = client.put(f"/api/files/upload/{upload_id}", params={"offset": offset}, content=part, headers=headers)
        assert reply.status_code == 200
        offset += len(part)
    done = client.post(f"/api/files/upload/{upload_id}/done", headers=headers)
    assert done.status_code == 200
    assert target.read_bytes() == b"".join(UPLOAD_PARTS)


def test_terminal_echoes_input_then_exits(client, logged_in):
    session_id = client.cookies[SESSION_COOKIE]
    headers = {**ORIGIN, "cookie": f"{SESSION_COOKIE}={session_id}"}
    with client.websocket_connect("/ws/terminal", headers=headers) as ws:
        ws.send_text(json.dumps({"type": "input", "data": ECHO_CMD}))
        assert ECHO_OUT in drain_until(ws, ECHO_OUT)
        ws.send_text(json.dumps({"type": "input", "data": EXIT_CMD}))
        assert exit_frame(ws) == {"type": "exit", "code": 0}


def test_logout_ends_access(client, logged_in):
    assert client.post("/api/auth/logout", headers=csrf_headers(logged_in)).status_code == 200
    assert client.get("/api/jobs").status_code == 401
