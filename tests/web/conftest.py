import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from saig_job.web.api import router as api_router
from saig_job.web.deps import ApiError, current_session, require_csrf
from saig_job.web.ws import router as ws_router
from support import USER_SESSION, FakeWorker, api_error_response

# ============================
# Entry point
# ============================


@pytest.fixture
def worker() -> FakeWorker:
    return FakeWorker()


@pytest.fixture
def make_client(worker):
    def build(session=USER_SESSION, enforce_csrf: bool = False) -> TestClient:
        app = FastAPI()
        app.include_router(api_router)
        app.include_router(ws_router)
        app.add_exception_handler(ApiError, api_error_response)
        app.state.worker_for = lambda _session: worker
        if session is not None:
            app.dependency_overrides[current_session] = lambda: session
        if not enforce_csrf:
            app.dependency_overrides[require_csrf] = lambda: None
        return TestClient(app)

    return build
