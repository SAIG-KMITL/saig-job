from __future__ import annotations

import math
import os
import pwd
import secrets
from typing import Any

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool
from starlette.requests import HTTPConnection

from saig_job.accounts.identity import ROOT_UID
from saig_job.accounts.pam import authenticate, passwd_entry
from saig_job.core.config import MIB, Config, WebConfig
from saig_job.web.errors import ApiError
from saig_job.web.session import Session

# ============================
# Config
# ============================

SESSION_COOKIE = "saig_session"
CSRF_HEADER = "X-CSRF-Token"
SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})
UNKNOWN_IP = "unknown"
BAD_LOGIN_TEXT = "wrong user name or password"
RATE_LIMIT_TEXT = "too many failed logins; wait and try again"
RETRY_AFTER_HEADER = "Retry-After"
LOGIN_REQUIRED_TEXT = "log in first"
CSRF_FAILED_TEXT = "bad CSRF token"
ADMIN_ONLY_TEXT = "admins only"
NOLOGIN_SHELLS = frozenset({"/usr/sbin/nologin", "/sbin/nologin", "/bin/false"})

router = APIRouter()

# ============================
# Types
# ============================


class LoginBody(BaseModel):
    username: str
    password: str


# ============================
# Helpers
# ============================


def account_config(cfg: Config, user: str) -> dict[str, Any]:
    return {
        "jobs_root": os.path.join(str(cfg.jobs_root), user),
        "upload_chunk_bytes": int(cfg.web.upload_chunk_mb * MIB),
    }


def session_reply(session: Session, cfg: Config) -> dict[str, Any]:
    user = session.user
    body = {"name": user.name, "uid": user.uid, "home": user.home, "is_admin": user.is_admin}
    config = account_config(cfg, user.name) | {"home": user.home}
    return {"user": body, "csrf": session.csrf, "config": config}


def login_allowed(pw: pwd.struct_passwd, web: WebConfig) -> bool:
    return (
        pw.pw_uid != ROOT_UID
        and pw.pw_uid >= web.min_uid
        and pw.pw_name not in web.deny_users
        and pw.pw_shell not in NOLOGIN_SHELLS
    )


def client_ip(request: Request) -> str:
    return request.client.host if request.client else UNKNOWN_IP


def set_session_cookie(response: Response, request: Request, session: Session) -> None:
    max_age = int(request.app.state.cfg.web.session_max_s)
    response.set_cookie(
        SESSION_COOKIE, session.id, max_age=max_age, path="/", httponly=True, secure=True, samesite="strict"
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(SESSION_COOKIE, path="/", httponly=True, secure=True, samesite="strict")


# ============================
# Dependencies
# ============================


def current_session(conn: HTTPConnection) -> Session | None:
    session_id = conn.cookies.get(SESSION_COOKIE)
    session = conn.app.state.sessions.get(session_id) if session_id else None
    if session is None and conn.scope["type"] == "http":
        raise ApiError(401, "unauthenticated", LOGIN_REQUIRED_TEXT)
    return session


def require_csrf(request: Request, session: Session = Depends(current_session)) -> Session:
    if request.method in SAFE_METHODS:
        return session
    sent = request.headers.get(CSRF_HEADER, "")
    if not secrets.compare_digest(sent.encode(), session.csrf.encode()):
        raise ApiError(403, "forbidden", CSRF_FAILED_TEXT)
    return session


def require_admin(session: Session = Depends(require_csrf)) -> Session:
    if not session.user.is_admin:
        raise ApiError(403, "forbidden", ADMIN_ONLY_TEXT)
    return session


# ============================
# Routes
# ============================


@router.post("/api/auth/login")
async def login(body: LoginBody, request: Request, response: Response) -> dict[str, Any]:
    state = request.app.state
    key = (client_ip(request), body.username)
    if state.limiter.blocked(key):
        wait = math.ceil(state.limiter.retry_after(key))
        raise ApiError(429, "rate_limited", RATE_LIMIT_TEXT, {RETRY_AFTER_HEADER: str(wait)})
    pw = passwd_entry(body.username)
    passed = pw is not None and login_allowed(pw, state.cfg.web)
    if passed:
        passed = await run_in_threadpool(authenticate, body.username, body.password, state.cfg.web.pam_service)
    if not passed:
        state.limiter.record_failure(key)
        raise ApiError(401, "unauthenticated", BAD_LOGIN_TEXT)
    state.limiter.reset(key)
    session = state.sessions.create(pw, is_admin=body.username in state.cfg.admins)
    set_session_cookie(response, request, session)
    return session_reply(session, state.cfg)


@router.post("/api/auth/logout")
def logout(request: Request, response: Response, session: Session = Depends(require_csrf)) -> dict[str, Any]:
    request.app.state.sessions.drop(session.id)
    clear_session_cookie(response)
    return {}


@router.get("/api/auth/me")
def me(request: Request, session: Session = Depends(current_session)) -> dict[str, Any]:
    return session_reply(session, request.app.state.cfg)
