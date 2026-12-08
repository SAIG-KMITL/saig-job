import pwd

from fastapi.responses import JSONResponse

from saig_job.daemon.client import DaemonDown
from saig_job.web.errors import ApiError
from saig_job.web.session import Session, SessionUser

# ============================
# Config
# ============================

DAEMON_METHOD = "daemon.request"
CSRF_TOKEN = "token"
DEFAULT_UID = 1000
DEFAULT_GID = 1000
DEFAULT_SHELL = "/bin/sh"

# ============================
# Helpers
# ============================


def passwd_for(name: str, home: str, uid: int = DEFAULT_UID, gid: int = DEFAULT_GID) -> pwd.struct_passwd:
    return pwd.struct_passwd((name, "x", uid, gid, "", home, DEFAULT_SHELL))


def build_session(pw: pwd.struct_passwd, *, is_admin: bool = False) -> Session:
    user = SessionUser.from_pw(pw, is_admin)
    return Session(id=f"sid-{pw.pw_name}", csrf=CSRF_TOKEN, user=user, created=0.0, last_seen=0.0)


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
