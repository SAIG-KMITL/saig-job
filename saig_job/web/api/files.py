from __future__ import annotations

import base64
import os
from collections.abc import AsyncIterator
from typing import Any
from urllib.parse import quote

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from saig_job.web.fileops import register_operations

try:
    from saig_job.web.errors import ApiError
except ImportError:

    class ApiError(Exception):
        def __init__(self, status: int, code: str, message: str) -> None:
            super().__init__(message)
            self.status = status
            self.code = code
            self.message = message

try:
    from saig_job.web.auth import current_session, require_csrf
except ImportError:

    def current_session(request: Request) -> Any:
        raise ApiError(status=401, code="unauthenticated", message="login required")

    def require_csrf(request: Request) -> None:
        raise ApiError(status=403, code="forbidden", message="csrf check unavailable")

try:
    from saig_job.web.privdrop import register
except ImportError:

    def register(name: str) -> Any:
        return lambda func: func

# ============================
# Config
# ============================

MIB = 1024 * 1024
API_PREFIX = "/api/files"
ATTACHMENT = "attachment; filename=\"{ascii}\"; filename*=UTF-8''{quoted}"
ASCII_FALLBACK = "download"
DOWNLOAD_MEDIA_TYPE = "application/octet-stream"
ZIP_SUFFIX = ".zip"

router = APIRouter(prefix=API_PREFIX, tags=["files"], dependencies=[Depends(current_session)])
register_operations(register)

# ============================
# Types
# ============================


class WriteBody(BaseModel):
    path: str
    text: str
    expected_mtime: float | None = None


class InitBody(BaseModel):
    path: str
    size: int


class PathBody(BaseModel):
    path: str


class RenameBody(BaseModel):
    src: str
    dst: str


class CopyBody(BaseModel):
    src: str
    dst: str


class DeleteBody(BaseModel):
    paths: list[str]

# ============================
# Helpers
# ============================


def roots_for(request: Request, session: Any) -> list[str]:
    cfg = request.app.state.cfg
    user = session.user
    return [os.path.realpath(user.home), os.path.join(str(cfg.jobs_root), user.name)]


def chunk_bytes(request: Request) -> int:
    return int(request.app.state.cfg.web.upload_chunk_mb * MIB)


async def call(request: Request, session: Any, method: str, *, scoped: bool = True, **params: Any) -> Any:
    worker = request.app.state.worker_for(session)
    if scoped:
        params["roots"] = roots_for(request, session)
    return await worker.call(method, **params)


def content_disposition(name: str) -> str:
    ascii_name = name.encode("ascii", "replace").decode("ascii").replace('"', "_")
    return ATTACHMENT.format(ascii=ascii_name, quoted=quote(name, safe=""))


async def stream_worker_file(request: Request, session: Any, source: str, temp: str | None) -> AsyncIterator[bytes]:
    chunk = chunk_bytes(request)
    offset = 0
    try:
        while True:
            reply = await call(request, session, "files.read_chunk", path=source, offset=offset, size=chunk)
            data = base64.b64decode(reply["data"])
            if not data:
                break
            offset += len(data)
            yield data
    finally:
        if temp is not None:
            await call(request, session, "files.release_temp", scoped=False, path=temp)

# ============================
# Read routes
# ============================


@router.get("/list")
async def list_folder(request: Request, path: str, session: Any = Depends(current_session)) -> dict[str, Any]:
    return await call(request, session, "files.list", path=path)


@router.get("/read")
async def read_file(request: Request, path: str, session: Any = Depends(current_session)) -> dict[str, Any]:
    return await call(request, session, "files.read", path=path)


@router.get("/download")
async def download(request: Request, path: str, session: Any = Depends(current_session)) -> StreamingResponse:
    info = await call(request, session, "files.stat", path=path)
    name = os.path.basename(path.rstrip("/")) or ASCII_FALLBACK
    headers = {"Content-Disposition": content_disposition(name)}
    if info["type"] == "dir":
        temp = (await call(request, session, "files.zip_dir_to_temp", path=path))["path"]
        headers["Content-Disposition"] = content_disposition(name + ZIP_SUFFIX)
        body = stream_worker_file(request, session, temp, temp)
    else:
        headers["Content-Length"] = str(info["size"])
        body = stream_worker_file(request, session, path, None)
    return StreamingResponse(body, media_type=DOWNLOAD_MEDIA_TYPE, headers=headers)

# ============================
# Write routes
# ============================


@router.put("/write", dependencies=[Depends(require_csrf)])
async def write_file(request: Request, body: WriteBody, session: Any = Depends(current_session)) -> dict[str, Any]:
    return await call(
        request, session, "files.write", path=body.path, text=body.text, expected_mtime=body.expected_mtime
    )


@router.post("/mkdir", dependencies=[Depends(require_csrf)])
async def make_folder(request: Request, body: PathBody, session: Any = Depends(current_session)) -> dict[str, Any]:
    return await call(request, session, "files.mkdir", path=body.path)


@router.post("/rename", dependencies=[Depends(require_csrf)])
async def rename_path(request: Request, body: RenameBody, session: Any = Depends(current_session)) -> dict[str, Any]:
    return await call(request, session, "files.rename", src=body.src, dst=body.dst)


@router.post("/copy", dependencies=[Depends(require_csrf)])
async def copy_path(request: Request, body: CopyBody, session: Any = Depends(current_session)) -> dict[str, Any]:
    return await call(request, session, "files.copy", src=body.src, dst=body.dst)


@router.post("/delete", dependencies=[Depends(require_csrf)])
async def delete_paths(request: Request, body: DeleteBody, session: Any = Depends(current_session)) -> dict[str, Any]:
    return await call(request, session, "files.delete", paths=body.paths)

# ============================
# Upload routes
# ============================


@router.post("/upload/init", dependencies=[Depends(require_csrf)])
async def upload_init(request: Request, body: InitBody, session: Any = Depends(current_session)) -> dict[str, Any]:
    return await call(request, session, "files.upload_init", path=body.path, size=body.size)


@router.put("/upload/{upload_id}", dependencies=[Depends(require_csrf)])
async def upload_chunk(
    upload_id: str,
    request: Request,
    offset: int = Query(ge=0),
    session: Any = Depends(current_session),
) -> dict[str, Any]:
    raw = await request.body()
    if len(raw) > chunk_bytes(request):
        raise ApiError(status=413, code="too_large", message="chunk is larger than the upload chunk size")
    data_b64 = base64.b64encode(raw).decode("ascii")
    return await call(
        request, session, "files.upload_chunk", scoped=False, upload_id=upload_id, offset=offset, data_b64=data_b64
    )


@router.post("/upload/{upload_id}/done", dependencies=[Depends(require_csrf)])
async def upload_done(upload_id: str, request: Request, session: Any = Depends(current_session)) -> dict[str, Any]:
    return await call(request, session, "files.upload_done", upload_id=upload_id)
