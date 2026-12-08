from types import SimpleNamespace

from fastapi.responses import JSONResponse

from saig_job.web.deps import ApiError, DaemonDown

# ============================
# Config
# ============================

USER_SESSION = SimpleNamespace(name="alice", is_admin=False, csrf="token")
ADMIN_SESSION = SimpleNamespace(name="root", is_admin=True, csrf="token")
DAEMON_METHOD = "daemon.request"

# ============================
# Helpers
# ============================


class FakeWorker:
    def __init__(self) -> None:
        self.replies: dict[str, list[dict]] = {}
        self.requests: list[dict] = []
        self.down = False

    async def call(self, method: str, **params):
        assert method == DAEMON_METHOD
        req = params["req"]
        self.requests.append(req)
        if self.down:
            raise DaemonDown()
        queued = self.replies[req["op"]]
        return queued.pop(0) if len(queued) > 1 else queued[0]


def api_error_response(_request, err: ApiError) -> JSONResponse:
    return JSONResponse(status_code=err.status, content={"error": {"code": err.code, "message": err.message}})
