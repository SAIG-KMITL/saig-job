from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from saig_job.core.log import get_logger

# ============================
# Config
# ============================

CODE_STATUS = {
    "bad_request": 400,
    "not_text": 400,
    "unauthenticated": 401,
    "forbidden": 403,
    "not_found": 404,
    "conflict": 409,
    "too_large": 413,
    "rate_limited": 429,
    "daemon_down": 502,
}
DEFAULT_STATUS = 500
STATUS_CODE = {
    400: "bad_request",
    401: "unauthenticated",
    403: "forbidden",
    404: "not_found",
    405: "bad_request",
    409: "conflict",
    413: "too_large",
    429: "rate_limited",
}
INTERNAL_CODE = "internal"
INTERNAL_MESSAGE = "internal server error"

log = get_logger("web")

# ============================
# Types
# ============================


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str, headers: dict[str, str] | None = None):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.headers = headers or {}


# ============================
# Helpers
# ============================


def status_for(code: str) -> int:
    return CODE_STATUS.get(code, DEFAULT_STATUS)


def api_error(code: str, message: str) -> ApiError:
    return ApiError(status_for(code), code, message)


def envelope(code: str, message: str) -> dict[str, Any]:
    return {"error": {"code": code, "message": message}}


def json_error(status: int, code: str, message: str, headers: dict[str, str] | None = None) -> JSONResponse:
    return JSONResponse(envelope(code, message), status_code=status, headers=headers)


def code_for_http_status(status: int) -> str:
    if status >= 500:
        return INTERNAL_CODE
    return STATUS_CODE.get(status, "bad_request")


# ============================
# Handlers
# ============================


async def handle_api_error(_: Request, err: ApiError) -> JSONResponse:
    return json_error(err.status, err.code, err.message, err.headers)


async def handle_http_error(_: Request, err: StarletteHTTPException) -> JSONResponse:
    return json_error(err.status_code, code_for_http_status(err.status_code), str(err.detail))


async def handle_validation_error(_: Request, err: RequestValidationError) -> JSONResponse:
    return json_error(400, "bad_request", "invalid request: " + str(err.errors()[0].get("msg", "")))


async def handle_unexpected(_: Request, err: Exception) -> JSONResponse:
    log.exception("unhandled error: %s", err)
    return json_error(500, INTERNAL_CODE, INTERNAL_MESSAGE)


# ============================
# Entry point
# ============================


def install_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ApiError, handle_api_error)
    app.add_exception_handler(StarletteHTTPException, handle_http_error)
    app.add_exception_handler(RequestValidationError, handle_validation_error)
    app.add_exception_handler(Exception, handle_unexpected)
