from collections.abc import Callable

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from support import FakeWorker, api_error_response, build_session, passwd_for

from saig_job.web.api import router as api_router
from saig_job.web.auth import current_session, require_csrf
from saig_job.web.errors import ApiError
from saig_job.web.session import Session
from saig_job.web.ws.logs import router as logs_router

# ============================
# Helpers
# ============================


def refuse_login() -> None:
    raise ApiError(401, "unauthenticated", "Log in first.")


# ============================
# Fixtures
# ============================


# Tests must not depend on whether the UI was built into saig_job/web/static.
@pytest.fixture(autouse=True)
def no_built_ui(tmp_path_factory, monkeypatch):
    monkeypatch.setattr("saig_job.web.app.STATIC_DIR", tmp_path_factory.mktemp("no-ui") / "missing")


@pytest.fixture
def session_for() -> Callable[..., Session]:
    def build(name: str = "alice", *, is_admin: bool = False) -> Session:
        return build_session(passwd_for(name, f"/home/{name}"), is_admin=is_admin)

    return build


@pytest.fixture
def worker() -> FakeWorker:
    return FakeWorker()


@pytest.fixture
def make_client(worker, session_for):
    def build(*, admin: bool = False, logged_in: bool = True, enforce_csrf: bool = False) -> TestClient:
        app = FastAPI()
        app.include_router(api_router)
        app.include_router(logs_router)
        app.add_exception_handler(ApiError, api_error_response)
        app.state.worker_for = lambda _session: worker
        session = session_for("root", is_admin=True) if admin else session_for()
        current = (lambda: session) if logged_in else refuse_login
        app.dependency_overrides[current_session] = current
        if not enforce_csrf:
            app.dependency_overrides[require_csrf] = current
        return TestClient(app)

    return build
