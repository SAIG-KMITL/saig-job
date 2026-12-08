import asyncio
import pwd
import threading

import pytest
from fastapi.testclient import TestClient
from support import FakeWorker, passwd_for

import saig_job.web.auth as auth
import saig_job.web.ws.terminal as terminal
from saig_job.core.config import load_config
from saig_job.web.app import create_app
from saig_job.web.session import SessionStore

# ============================
# Config
# ============================

BASE_URL = "https://testserver"
ORIGIN = {"origin": BASE_URL}
LOGIN = "/api/auth/login"
LOGOUT = "/api/auth/logout"
ME = "/api/auth/me"
TERMINAL = "/ws/terminal"
LOGS = "/ws/logs/4"
PASSWORDS = {"alice": "secret"}
SESSION_ENDED = 4401
SESSION_COOKIE = "saig_session"
IDLE_S = 60
CLOSE_TIMEOUT_S = 5.0
LOG_REPLY = {"ok": True, "data": "", "offset": 0, "status": "running", "log_path": "/x"}
LOG_DONE = {"ok": True, "data": "", "offset": 0, "status": "done", "log_path": "/x"}

# ============================
# Types
# ============================


class FakeShell:
    def __init__(self) -> None:
        self.pid = 1
        self.closed = False

    async def read(self) -> bytes:
        await asyncio.Event().wait()
        return b""

    async def wait(self) -> int:
        await asyncio.Event().wait()
        return 0

    def write(self, data: bytes) -> None:
        return None

    def resize(self, cols: int, rows: int) -> None:
        return None

    async def close(self) -> None:
        self.closed = True


class FlippingWorker(FakeWorker):
    def __init__(self) -> None:
        super().__init__()
        self.status = "running"
        self.closed = False

    async def call(self, method: str, **params):
        if params["req"]["op"] == "logs":
            return {**LOG_REPLY, "status": self.status}
        return await super().call(method, **params)

    def close(self) -> None:
        self.closed = True


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


# ============================
# Helpers
# ============================


def fake_pw(name: str) -> pwd.struct_passwd:
    return passwd_for(name, f"/home/{name}")


def make_cfg(tmp_path):
    path = tmp_path / "config.yaml"
    path.write_text(f"web: {{session_idle_s: {IDLE_S}}}\n", encoding="utf-8")
    return load_config(path)


def login(client: TestClient) -> str:
    reply = client.post(LOGIN, json={"username": "alice", "password": PASSWORDS["alice"]})
    assert reply.status_code == 200
    return reply.json()["csrf"]


def logout(client: TestClient, csrf: str) -> None:
    assert client.post(LOGOUT, headers={"X-CSRF-Token": csrf}).status_code == 200


def socket_headers(client: TestClient) -> dict[str, str]:
    return ORIGIN | {"cookie": f"{SESSION_COOKIE}={client.cookies[SESSION_COOKIE]}"}


def next_close(ws) -> dict:
    result: dict = {}

    def read_until_close() -> None:
        frame = ws.receive()
        while frame["type"] != "websocket.close":
            frame = ws.receive()
        result.update(frame)

    reader = threading.Thread(target=read_until_close, daemon=True)
    reader.start()
    reader.join(CLOSE_TIMEOUT_S)
    return result


# ============================
# Fixtures
# ============================


@pytest.fixture(autouse=True)
def login_as_alice(monkeypatch):
    monkeypatch.setattr(auth, "authenticate", lambda username, password, service: PASSWORDS.get(username) == password)
    monkeypatch.setattr(auth, "passwd_entry", lambda name: fake_pw(name) if name in PASSWORDS else None)


@pytest.fixture
def shells(monkeypatch) -> list[FakeShell]:
    opened: list[FakeShell] = []

    def fake_spawn(*args, **kwargs) -> FakeShell:
        shell = FakeShell()
        opened.append(shell)
        return shell

    monkeypatch.setattr(terminal, "spawn_shell", fake_spawn)
    return opened


@pytest.fixture
def worker() -> FlippingWorker:
    return FlippingWorker()


# ============================
# Terminal
# ============================


def test_logout_closes_terminal_socket_and_its_shell(tmp_path, shells):
    app = create_app(make_cfg(tmp_path), worker_factory=lambda _pw: FlippingWorker())
    client = TestClient(app, base_url=BASE_URL)
    csrf = login(client)
    with client.websocket_connect(TERMINAL, headers=socket_headers(client)) as ws:
        logout(client, csrf)
        frame = next_close(ws)
    assert frame.get("code") == SESSION_ENDED
    assert shells[0].closed


def test_idle_expiry_closes_terminal_socket_and_its_shell(tmp_path, shells):
    clock = FakeClock()
    app = create_app(make_cfg(tmp_path), store=SessionStore(make_cfg(tmp_path).web, clock=clock))
    client = TestClient(app, base_url=BASE_URL)
    login(client)
    with client.websocket_connect(TERMINAL, headers=socket_headers(client)) as ws:
        clock.now += IDLE_S + 1
        assert client.get(ME).status_code == 401
        frame = next_close(ws)
    assert frame.get("code") == SESSION_ENDED
    assert shells[0].closed


# ============================
# Log stream
# ============================


def test_logout_closes_log_stream(tmp_path, worker, monkeypatch):
    monkeypatch.setattr("saig_job.web.ws.logs.POLL_INTERVAL_S", 0.5)
    app = create_app(make_cfg(tmp_path), worker_factory=lambda _pw: worker)
    client = TestClient(app, base_url=BASE_URL)
    csrf = login(client)
    with client.websocket_connect(LOGS, headers=socket_headers(client)) as ws:
        logout(client, csrf)
        worker.status = "done"
        frame = next_close(ws)
    assert frame.get("code") == SESSION_ENDED
