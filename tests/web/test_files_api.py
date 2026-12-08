from __future__ import annotations

import io
import os
import zipfile
from types import SimpleNamespace

import pytest
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

from saig_job.web.api import files
from saig_job.web.api.files import router
from saig_job.web.errors import ApiError
from saig_job.web.fileops import OPERATIONS, FileError
from support import build_session, passwd_for

# ============================
# Config
# ============================

HTTP_STATUS = {
    "bad_request": 400,
    "forbidden": 403,
    "not_found": 404,
    "conflict": 409,
    "too_large": 413,
    "not_text": 400,
    "internal": 500,
}
CHUNK_BYTES = 16
MIB = 1024 * 1024

# ============================
# Fakes
# ============================


class FakeWorker:
    def __init__(self) -> None:
        self.calls: list[str] = []

    async def call(self, method: str, **params):
        self.calls.append(method)
        try:
            return OPERATIONS[method.split(".", 1)[1]](**params)
        except FileError as error:
            raise ApiError(status=HTTP_STATUS[error.code], code=error.code, message=error.message) from error


async def api_error_response(request: Request, error: ApiError) -> JSONResponse:
    return JSONResponse(
        status_code=error.status, content={"error": {"code": error.code, "message": error.message}}
    )


@pytest.fixture
def env(tmp_path):
    home = tmp_path / "home" / "alice"
    jobs = tmp_path / "jobs"
    (home).mkdir(parents=True)
    (jobs / "alice").mkdir(parents=True)
    outside = tmp_path / "outside"
    outside.mkdir()
    worker = FakeWorker()
    app = FastAPI()
    app.include_router(router)
    app.state.cfg = SimpleNamespace(jobs_root=jobs, web=SimpleNamespace(upload_chunk_mb=CHUNK_BYTES / MIB))
    app.add_exception_handler(ApiError, api_error_response)
    app.state.worker_for = lambda session: worker
    session = build_session(passwd_for("alice", str(home)))
    app.dependency_overrides[files.current_session] = lambda: session
    app.dependency_overrides[files.require_csrf] = lambda: None
    client = TestClient(app)
    return SimpleNamespace(client=client, home=str(home), outside=str(outside), worker=worker)

# ============================
# Tests
# ============================


def test_write_then_read_round_trip(env):
    path = os.path.join(env.home, "notes.txt")

    written = env.client.put("/api/files/write", json={"path": path, "text": "hi"})
    read = env.client.get("/api/files/read", params={"path": path})

    assert written.status_code == 200
    assert read.json()["text"] == "hi"
    assert read.json()["mtime"] == written.json()["mtime"]


def test_write_with_stale_mtime_is_409(env):
    path = os.path.join(env.home, "stale.txt")
    env.client.put("/api/files/write", json={"path": path, "text": "one"})

    reply = env.client.put("/api/files/write", json={"path": path, "text": "two", "expected_mtime": 1.0})

    assert reply.status_code == 409
    assert reply.json()["error"]["code"] == "conflict"


def test_list_returns_entries(env):
    os.mkdir(os.path.join(env.home, "dir"))

    reply = env.client.get("/api/files/list", params={"path": env.home})

    assert reply.status_code == 200
    assert [entry["name"] for entry in reply.json()["entries"]] == ["dir"]


def test_traversal_is_403(env):
    escape = os.path.join(env.home, "..", "outside", "x.txt")

    reply = env.client.get("/api/files/read", params={"path": escape})

    assert reply.status_code == 403
    assert reply.json()["error"]["code"] == "forbidden"


def test_file_download_streams_bytes_with_disposition(env):
    path = os.path.join(env.home, "report é.txt")
    with open(path, "wb") as handle:
        handle.write(b"x" * 50 + b"y" * 50)

    reply = env.client.get("/api/files/download", params={"path": path})

    assert reply.status_code == 200
    assert reply.content == b"x" * 50 + b"y" * 50
    assert "filename*=UTF-8''report%20%C3%A9.txt" in reply.headers["content-disposition"]


def test_folder_download_is_zip(env):
    folder = os.path.join(env.home, "proj")
    os.makedirs(os.path.join(folder, "inner"))
    with open(os.path.join(folder, "inner", "a.txt"), "w") as handle:
        handle.write("A")

    reply = env.client.get("/api/files/download", params={"path": folder})

    assert reply.status_code == 200
    assert reply.headers["content-disposition"].endswith("filename*=UTF-8''proj.zip")
    archive = zipfile.ZipFile(io.BytesIO(reply.content))
    assert archive.read("proj/inner/a.txt") == b"A"


def test_upload_in_three_chunks_then_wrong_offset_is_409(env):
    target = os.path.join(env.home, "big.bin")
    data = b"abcdefghijklmnopqrstuvwxyz0123456789"
    init = env.client.post("/api/files/upload/init", json={"path": target, "size": len(data)})
    upload_id = init.json()["upload_id"]

    for offset in range(0, len(data), CHUNK_BYTES):
        piece = data[offset : offset + CHUNK_BYTES]
        reply = env.client.put(f"/api/files/upload/{upload_id}", params={"offset": offset}, content=piece)
        assert reply.status_code == 200
    wrong = env.client.put(f"/api/files/upload/{upload_id}", params={"offset": 3}, content=b"zz")
    done = env.client.post(f"/api/files/upload/{upload_id}/done")

    assert wrong.status_code == 409
    assert done.status_code == 200
    with open(target, "rb") as handle:
        assert handle.read() == data


def test_delete_upload_aborts_and_removes_temp(env):
    target = os.path.join(env.home, "aborted.bin")
    upload_id = env.client.post("/api/files/upload/init", json={"path": target, "size": 10}).json()["upload_id"]
    env.client.put(f"/api/files/upload/{upload_id}", params={"offset": 0}, content=b"abc")

    reply = env.client.delete(f"/api/files/upload/{upload_id}")

    assert reply.status_code == 200
    assert reply.json() == {}
    assert os.listdir(env.home) == []
    assert "files.upload_abort" in env.worker.calls


def test_chunk_larger_than_limit_is_413(env):
    target = os.path.join(env.home, "limit.bin")
    upload_id = env.client.post("/api/files/upload/init", json={"path": target, "size": 100}).json()["upload_id"]

    reply = env.client.put(f"/api/files/upload/{upload_id}", params={"offset": 0}, content=b"x" * 2000)

    assert reply.status_code == 413


def test_mkdir_rename_copy_delete_routes(env):
    folder = os.path.join(env.home, "a")
    moved = os.path.join(env.home, "b")
    copied = os.path.join(env.home, "c")

    assert env.client.post("/api/files/mkdir", json={"path": folder}).status_code == 200
    assert env.client.post("/api/files/rename", json={"src": folder, "dst": moved}).status_code == 200
    assert env.client.post("/api/files/copy", json={"src": moved, "dst": copied}).status_code == 200
    assert env.client.post("/api/files/delete", json={"paths": [moved, copied]}).status_code == 200

    assert not os.path.exists(moved)
    assert not os.path.exists(copied)
