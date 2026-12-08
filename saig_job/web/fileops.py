from __future__ import annotations

import base64
import binascii
import errno
import functools
import os
import shutil
import stat
import tempfile
import uuid
import zipfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# ============================
# Config
# ============================

MAX_READ_BYTES = 2 * 1024 * 1024
MAX_CHUNK_BYTES = 16 * 1024 * 1024
UPLOAD_TEMP_PREFIX = ".{name}.saig-upload-{upload_id}"
ZIP_PREFIX = "saig-zip-"
ZIP_SUFFIX = ".zip"

# ============================
# Types
# ============================


class FileError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass
class UploadState:
    target: str
    temp: str
    size: int
    received: int


# ============================
# State
# ============================

_uploads: dict[str, UploadState] = {}
_temp_outputs: set[str] = set()

# ============================
# Helpers
# ============================


def _os_error_code(error: OSError) -> str:
    if isinstance(error, FileNotFoundError):
        return "not_found"
    if isinstance(error, PermissionError):
        return "forbidden"
    if isinstance(error, (FileExistsError, IsADirectoryError, NotADirectoryError)):
        return "conflict"
    if error.errno == errno.ENOTEMPTY:
        return "conflict"
    if error.errno == errno.EINVAL:
        return "bad_request"
    return "internal"


def _translate_errors(func: Callable[..., Any]) -> Callable[..., Any]:
    @functools.wraps(func)
    def wrapper(**params: Any) -> Any:
        try:
            return func(**params)
        except FileError:
            raise
        except OSError as error:
            raise FileError(_os_error_code(error), error.strerror or str(error)) from error
        except shutil.Error as error:
            raise FileError("bad_request", str(error)) from error

    return wrapper


def _real_roots(roots: list[str]) -> list[str]:
    return [os.path.realpath(root) for root in roots]


def _entry_path(path: str) -> str:
    parent, name = os.path.split(os.path.normpath(path))
    return os.path.join(os.path.realpath(parent), name)


def resolve(path: Any, roots: list[str], follow: bool = True, allow_root: bool = True) -> str:
    if not isinstance(path, str) or not os.path.isabs(path):
        raise FileError("bad_request", "path must be absolute")
    real = os.path.realpath(path) if follow else _entry_path(path)
    for root in _real_roots(roots):
        if real == root and allow_root:
            return real
        if real.startswith(root + os.sep):
            return real
    raise FileError("forbidden", "path is outside the allowed folders")


def _mtime_or_none(path: str) -> float | None:
    try:
        return os.stat(path).st_mtime
    except FileNotFoundError:
        return None


def _entry_type(mode: int) -> str:
    if stat.S_ISLNK(mode):
        return "link"
    if stat.S_ISDIR(mode):
        return "dir"
    return "file"


def _entry(name: str, full: str) -> dict[str, Any]:
    info = os.lstat(full)
    return {
        "name": name,
        "type": _entry_type(info.st_mode),
        "size": info.st_size,
        "mtime": info.st_mtime,
        "mode": stat.S_IMODE(info.st_mode),
    }


def _require_int(value: Any, key: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise FileError("bad_request", f"{key} must be a non-negative integer")
    return value


def _upload(upload_id: str) -> UploadState:
    state = _uploads.get(upload_id)
    if state is None:
        raise FileError("not_found", "unknown upload")
    return state


def _write_bytes(path: str, data: bytes, mode: str) -> None:
    with open(path, mode) as handle:
        handle.write(data)


# ============================
# File operations
# ============================


def list_dir(path: str, roots: list[str]) -> dict[str, Any]:
    real = resolve(path, roots)
    if not os.path.isdir(real):
        raise FileError("bad_request", "not a folder")
    with os.scandir(real) as scan:
        names = sorted(entry.name for entry in scan)
    return {"path": path, "entries": [_entry(name, os.path.join(real, name)) for name in names]}


def read_text(path: str, roots: list[str]) -> dict[str, Any]:
    real = resolve(path, roots)
    if os.path.isdir(real):
        raise FileError("bad_request", "is a folder")
    info = os.stat(real)
    if info.st_size > MAX_READ_BYTES:
        raise FileError("too_large", "file is larger than 2 MB")
    with open(real, "rb") as handle:
        data = handle.read()
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise FileError("not_text", "file is not UTF-8 text") from error
    return {"text": text, "mtime": info.st_mtime}


def write_text(path: str, text: str, expected_mtime: float | None, roots: list[str]) -> dict[str, Any]:
    real = resolve(path, roots)
    if expected_mtime is not None and _mtime_or_none(real) != expected_mtime:
        raise FileError("conflict", "file changed since it was read")
    data = text.encode("utf-8")
    if len(data) > MAX_READ_BYTES:
        raise FileError("too_large", "text is larger than 2 MB")
    _write_bytes(real, data, "wb")
    return {"mtime": os.stat(real).st_mtime}


def mkdir(path: str, roots: list[str]) -> dict[str, Any]:
    os.mkdir(resolve(path, roots, follow=False, allow_root=False))
    return {}


def rename(src: str, dst: str, roots: list[str]) -> dict[str, Any]:
    source = resolve(src, roots, follow=False, allow_root=False)
    target = resolve(dst, roots, follow=False, allow_root=False)
    if os.path.lexists(target):
        raise FileError("conflict", "destination already exists")
    os.rename(source, target)
    return {}


def copy(src: str, dst: str, roots: list[str]) -> dict[str, Any]:
    source = resolve(src, roots)
    target = resolve(dst, roots, follow=False, allow_root=False)
    if os.path.lexists(target):
        raise FileError("conflict", "destination already exists")
    if os.path.isdir(source) and target.startswith(source + os.sep):
        raise FileError("bad_request", "cannot copy a folder into itself")
    if os.path.isdir(source):
        shutil.copytree(source, target, symlinks=True)
    else:
        shutil.copy2(source, target)
    return {}


def delete(paths: list[str], roots: list[str]) -> dict[str, Any]:
    targets = [resolve(path, roots, follow=False, allow_root=False) for path in paths]
    for target in targets:
        if not os.path.lexists(target):
            raise FileError("not_found", "path does not exist")
    for target in targets:
        if os.path.isdir(target) and not os.path.islink(target):
            shutil.rmtree(target)
        else:
            os.remove(target)
    return {}


def stat_path(path: str, roots: list[str]) -> dict[str, Any]:
    real = resolve(path, roots, follow=False)
    return _entry(os.path.basename(real), real)


def upload_init(path: str, size: Any, roots: list[str]) -> dict[str, Any]:
    _require_int(size, "size")
    target = resolve(path, roots, follow=False, allow_root=False)
    if os.path.isdir(target) and not os.path.islink(target):
        raise FileError("conflict", "destination is a folder")
    folder, name = os.path.split(target)
    os.makedirs(folder, exist_ok=True)
    upload_id = uuid.uuid4().hex
    temp = os.path.join(folder, UPLOAD_TEMP_PREFIX.format(name=name, upload_id=upload_id))
    _write_bytes(temp, b"", "xb")
    _uploads[upload_id] = UploadState(target=target, temp=temp, size=size, received=0)
    return {"upload_id": upload_id}


def upload_chunk(upload_id: str, offset: Any, data_b64: str) -> dict[str, Any]:
    state = _upload(upload_id)
    _require_int(offset, "offset")
    if offset != state.received:
        raise FileError("conflict", f"expected offset {state.received}")
    try:
        data = base64.b64decode(data_b64, validate=True)
    except (binascii.Error, ValueError) as error:
        raise FileError("bad_request", "chunk is not valid base64") from error
    if state.received + len(data) > state.size:
        raise FileError("bad_request", "chunk exceeds the declared size")
    _write_bytes(state.temp, data, "ab")
    state.received += len(data)
    return {"received": state.received}


def upload_done(upload_id: str, roots: list[str]) -> dict[str, Any]:
    state = _uploads.pop(upload_id, None)
    if state is None:
        raise FileError("not_found", "unknown upload")
    try:
        if state.received != state.size:
            raise FileError("bad_request", "upload is incomplete")
        target = resolve(state.target, roots, follow=False, allow_root=False)
        os.replace(state.temp, target)
    finally:
        Path(state.temp).unlink(missing_ok=True)
    return {"path": state.target}


def upload_abort(upload_id: str) -> dict[str, Any]:
    state = _uploads.pop(upload_id, None)
    if state is not None:
        Path(state.temp).unlink(missing_ok=True)
    return {}


def read_chunk(path: str, offset: Any, size: Any, roots: list[str]) -> dict[str, Any]:
    real = path if path in _temp_outputs else resolve(path, roots)
    if os.path.isdir(real):
        raise FileError("bad_request", "is a folder")
    _require_int(offset, "offset")
    _require_int(size, "size")
    with open(real, "rb") as handle:
        handle.seek(offset)
        data = handle.read(min(size, MAX_CHUNK_BYTES))
        total = os.fstat(handle.fileno()).st_size
    return {"data": base64.b64encode(data).decode("ascii"), "size": total}


def _zip_members(folder: str) -> list[tuple[str, str]]:
    parent = os.path.dirname(folder)
    members = []
    for dirpath, dirnames, filenames in os.walk(folder):
        for name in dirnames + filenames:
            full = os.path.join(dirpath, name)
            if not os.path.islink(full):
                members.append((full, os.path.relpath(full, parent)))
    return members


def zip_dir_to_temp(path: str, roots: list[str]) -> dict[str, Any]:
    folder = resolve(path, roots)
    if not os.path.isdir(folder):
        raise FileError("bad_request", "not a folder")
    fd, temp = tempfile.mkstemp(prefix=ZIP_PREFIX, suffix=ZIP_SUFFIX)
    os.close(fd)
    _temp_outputs.add(temp)
    with zipfile.ZipFile(temp, "w", zipfile.ZIP_DEFLATED, allowZip64=True) as archive:
        for full, arcname in _zip_members(folder):
            archive.write(full, arcname)
    return {"path": temp}


def release_temp(path: str) -> dict[str, Any]:
    if path not in _temp_outputs:
        raise FileError("forbidden", "not a temporary output")
    _temp_outputs.discard(path)
    Path(path).unlink(missing_ok=True)
    return {}


# ============================
# Registry
# ============================

OPERATIONS: dict[str, Callable[..., Any]] = {
    name: _translate_errors(func)
    for name, func in {
        "list": list_dir,
        "read": read_text,
        "write": write_text,
        "mkdir": mkdir,
        "rename": rename,
        "copy": copy,
        "delete": delete,
        "stat": stat_path,
        "upload_init": upload_init,
        "upload_chunk": upload_chunk,
        "upload_done": upload_done,
        "upload_abort": upload_abort,
        "read_chunk": read_chunk,
        "zip_dir_to_temp": zip_dir_to_temp,
        "release_temp": release_temp,
    }.items()
}


def as_worker_method(func: Callable[..., Any]) -> Callable[..., Any]:
    @functools.wraps(func)
    def method(_ctx: Any, **params: Any) -> Any:
        return func(**params)

    return method


def register_operations(register: Callable[[str], Callable[[Callable[..., Any]], Any]]) -> None:
    for name, func in OPERATIONS.items():
        register(f"files.{name}")(as_worker_method(func))
