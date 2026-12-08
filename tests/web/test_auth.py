import os
import pwd
from pathlib import Path

import pytest
from fastapi import Depends, WebSocket
from fastapi.testclient import TestClient

import saig_job.accounts.pam as pam
import saig_job.web.auth as auth
from saig_job.core.config import MIB, load_config
from saig_job.web.app import create_app
from saig_job.web.auth import current_session, require_admin
from saig_job.web.session import SessionStore

PASSWORDS = {"alice": "secret", "bob": "hunter2"}
BASE_URL = "https://testserver"
LOGIN = "/api/auth/login"
ADMIN_ROUTE = "/api/test/admin"


class FakeWorker:
    def __init__(self):
        self.closed = False

    def close(self):
        self.closed = True


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def fake_pw(name):
    return pwd.struct_passwd((name, "x", 1001, 1001, "", "/home/" + name, "/bin/sh"))


def fake_authenticate(username, password, service):
    return PASSWORDS.get(username) == password


def fake_passwd_entry(name):
    return fake_pw(name) if name in PASSWORDS else None


@pytest.fixture
def patched(monkeypatch):
    monkeypatch.setattr(auth, "authenticate", fake_authenticate)
    monkeypatch.setattr(auth, "passwd_entry", fake_passwd_entry)


def make_cfg(tmp_path: Path, text: str = ""):
    path = tmp_path / "config.yaml"
    path.write_text(text, encoding="utf-8")
    return load_config(path)


def make_app(cfg, store=None):
    workers = []

    def factory(pw):
        worker = FakeWorker()
        workers.append(worker)
        return worker

    app = create_app(cfg, store=store, worker_factory=factory)
    app.state.test_workers = workers
    app.add_api_route(
        ADMIN_ROUTE, lambda session=Depends(require_admin): {"user": session.user.name}, methods=["GET", "POST"]
    )
    return app


def login(client, username="alice", password="secret"):
    return client.post(LOGIN, json={"username": username, "password": password})


@pytest.fixture
def cfg(tmp_path):
    return make_cfg(tmp_path, "admins: [alice]\n")


def test_login_ok_returns_user_and_csrf(cfg, patched):
    client = TestClient(make_app(cfg), base_url=BASE_URL)

    reply = login(client)

    assert reply.status_code == 200
    body = reply.json()
    assert body["user"] == {"name": "alice", "uid": 1001, "home": "/home/alice", "is_admin": True}
    assert body["csrf"]


def test_login_sets_strict_http_only_secure_cookie(cfg, patched):
    client = TestClient(make_app(cfg), base_url=BASE_URL)

    cookie = login(client).headers["set-cookie"]

    assert cookie.startswith("saig_session=")
    for flag in ("HttpOnly", "Secure", "SameSite=strict", "Path=/"):
        assert flag in cookie


def test_login_bad_password_is_401_and_sets_no_cookie(cfg, patched):
    client = TestClient(make_app(cfg), base_url=BASE_URL)

    reply = login(client, password="wrong")

    assert reply.status_code == 401
    assert reply.json()["error"]["code"] == "unauthenticated"
    assert "set-cookie" not in reply.headers


def test_empty_password_is_rejected(cfg, patched):
    client = TestClient(make_app(cfg), base_url=BASE_URL)

    assert login(client, password="").status_code == 401


def test_rate_limit_blocks_even_correct_password(tmp_path, patched):
    cfg = make_cfg(tmp_path, "web: {login_max_fails: 2, login_window_s: 300}\n")
    client = TestClient(make_app(cfg), base_url=BASE_URL)

    login(client, password="x")
    login(client, password="y")
    reply = login(client)

    assert reply.status_code == 429
    assert reply.json()["error"]["code"] == "rate_limited"


def test_rate_limit_reply_has_retry_after_seconds(tmp_path, patched):
    cfg = make_cfg(tmp_path, "web: {login_max_fails: 1, login_window_s: 300}\n")
    client = TestClient(make_app(cfg), base_url=BASE_URL)
    login(client, password="x")

    reply = login(client)

    assert reply.status_code == 429
    assert 0 < int(reply.headers["retry-after"]) <= 300


def test_login_and_me_return_account_config(cfg, patched):
    client = TestClient(make_app(cfg), base_url=BASE_URL)
    login_config = login(client).json()["config"]
    me_config = client.get("/api/auth/me").json()["config"]

    expected = {
        "jobs_root": os.path.join(str(cfg.jobs_root), "alice"),
        "upload_chunk_bytes": int(cfg.web.upload_chunk_mb * MIB),
        "home": "/home/alice",
    }
    assert login_config == expected
    assert me_config == expected


def test_me_requires_session_then_returns_user(cfg, patched):
    client = TestClient(make_app(cfg), base_url=BASE_URL)
    assert client.get("/api/auth/me").status_code == 401

    login(client)
    reply = client.get("/api/auth/me")

    assert reply.status_code == 200
    assert reply.json()["user"]["name"] == "alice"


def test_post_without_csrf_header_is_rejected(cfg, patched):
    client = TestClient(make_app(cfg), base_url=BASE_URL)
    login(client)

    reply = client.post("/api/auth/logout")

    assert reply.status_code == 403
    assert reply.json()["error"]["code"] == "forbidden"


def test_post_with_wrong_csrf_header_is_rejected(cfg, patched):
    client = TestClient(make_app(cfg), base_url=BASE_URL)
    login(client)

    reply = client.post("/api/auth/logout", headers={"X-CSRF-Token": "nope"})

    assert reply.status_code == 403


def test_logout_with_csrf_drops_session_and_closes_worker(cfg, patched):
    app = make_app(cfg)
    client = TestClient(app, base_url=BASE_URL)
    csrf = login(client).json()["csrf"]
    session = app.state.sessions.get(client.cookies["saig_session"])
    app.state.worker_for(session)

    reply = client.post("/api/auth/logout", headers={"X-CSRF-Token": csrf})

    assert reply.status_code == 200
    assert app.state.test_workers[0].closed
    assert client.get("/api/auth/me").status_code == 401


def test_idle_expiry_returns_401_and_closes_worker(tmp_path, patched):
    cfg = make_cfg(tmp_path, "web: {session_idle_s: 60}\n")
    clock = FakeClock()
    app = make_app(cfg, store=SessionStore(cfg.web, clock=clock))
    client = TestClient(app, base_url=BASE_URL)
    login(client)
    app.state.worker_for(app.state.sessions.get(client.cookies["saig_session"]))

    clock.now += 61

    assert client.get("/api/auth/me").status_code == 401
    assert app.state.test_workers[0].closed


def test_admin_gate_rejects_non_admin(cfg, patched):
    client = TestClient(make_app(cfg), base_url=BASE_URL)
    login(client, username="bob", password="hunter2")

    assert client.get(ADMIN_ROUTE).status_code == 403


def test_admin_gate_allows_admin_and_checks_csrf_on_writes(cfg, patched):
    client = TestClient(make_app(cfg), base_url=BASE_URL)
    csrf = login(client).json()["csrf"]

    assert client.get(ADMIN_ROUTE).json() == {"user": "alice"}
    assert client.post(ADMIN_ROUTE).status_code == 403
    assert client.post(ADMIN_ROUTE, headers={"X-CSRF-Token": csrf}).status_code == 200


def test_websocket_session_is_none_without_cookie_and_set_with_cookie(cfg, patched):
    app = make_app(cfg)

    @app.websocket("/ws/test")
    async def ws_probe(websocket: WebSocket, session=Depends(current_session)):
        await websocket.accept()
        await websocket.send_json({"authed": session is not None})
        await websocket.close()

    client = TestClient(app, base_url=BASE_URL)
    with client.websocket_connect("/ws/test") as ws:
        assert ws.receive_json() == {"authed": False}

    session_id = login(client).cookies["saig_session"]
    with client.websocket_connect("/ws/test", headers={"cookie": f"saig_session={session_id}"}) as ws:
        assert ws.receive_json() == {"authed": True}


def test_security_headers_on_every_response(cfg, patched):
    client = TestClient(make_app(cfg), base_url=BASE_URL)

    reply = client.get("/api/auth/me")

    assert reply.headers["x-frame-options"] == "DENY"
    assert reply.headers["referrer-policy"] == "no-referrer"
    assert reply.headers["content-security-policy"].startswith("default-src 'self'")
    assert "ws:" in reply.headers["content-security-policy"]


def test_pam_rejects_empty_password_and_unknown_user_without_backend(monkeypatch):
    calls = []

    class Backend:
        def authenticate(self, username, password, service):
            calls.append((username, password, service))
            return True

    monkeypatch.setattr(pam, "_backend", Backend())
    monkeypatch.setattr(pam, "passwd_entry", fake_passwd_entry)

    assert pam.authenticate("alice", "", "login") is False
    assert pam.authenticate("mallory", "pw", "login") is False
    assert calls == []
    assert pam.authenticate("alice", "secret", "login") is True
    assert calls == [("alice", "secret", "login")]


def account(name, uid=1001, shell="/bin/sh"):
    return pwd.struct_passwd((name, "x", uid, uid, "", "/home/" + name, shell))


@pytest.fixture
def accounts(monkeypatch):
    table = {
        "alice": account("alice"),
        "root": account("root", uid=0, shell="/bin/bash"),
        "daemon": account("daemon", uid=999),
        "nobody": account("nobody", uid=1002, shell="/usr/sbin/nologin"),
        "sysd": account("sysd", uid=1003, shell="/sbin/nologin"),
        "guest": account("guest", uid=1004, shell="/bin/false"),
        "mallory": account("mallory", uid=1005),
    }
    pam_calls = []

    def fake_pam(username, password, service):
        pam_calls.append(username)
        return password == "secret"

    monkeypatch.setattr(auth, "passwd_entry", table.get)
    monkeypatch.setattr(auth, "authenticate", fake_pam)
    return pam_calls


REFUSED_ACCOUNTS = ["root", "daemon", "nobody", "sysd", "guest"]


@pytest.mark.parametrize("name", REFUSED_ACCOUNTS)
def test_refused_account_gets_generic_error_without_pam(name, cfg, accounts):
    client = TestClient(make_app(cfg), base_url=BASE_URL)

    reply = login(client, username=name)

    assert reply.status_code == 401
    assert reply.json()["error"] == {"code": "unauthenticated", "message": auth.BAD_LOGIN_TEXT}
    assert "set-cookie" not in reply.headers
    assert accounts == []


def test_denied_user_is_refused_without_pam(tmp_path, accounts):
    cfg = make_cfg(tmp_path, "web: {deny_users: [mallory]}\n")
    client = TestClient(make_app(cfg), base_url=BASE_URL)

    reply = login(client, username="mallory")

    assert reply.status_code == 401
    assert accounts == []


def test_unknown_user_gets_same_error_as_refused_one(cfg, accounts):
    client = TestClient(make_app(cfg), base_url=BASE_URL)

    unknown = login(client, username="ghost")
    refused = login(client, username="root")

    assert unknown.status_code == refused.status_code == 401
    assert unknown.json() == refused.json()


def test_refused_login_counts_toward_rate_limit(tmp_path, accounts):
    cfg = make_cfg(tmp_path, "web: {login_max_fails: 1, login_window_s: 300}\n")
    client = TestClient(make_app(cfg), base_url=BASE_URL)

    login(client, username="root")
    reply = login(client, username="root")

    assert reply.status_code == 429


def test_allowed_account_reaches_pam(cfg, accounts):
    client = TestClient(make_app(cfg), base_url=BASE_URL)

    assert login(client, username="alice").status_code == 200
    assert accounts == ["alice"]
