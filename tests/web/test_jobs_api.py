import pytest

import saig_job.web.api as api
from saig_job.jobs.templates import JOB_TEMPLATE
from support import ADMIN_SESSION, USER_SESSION

# ============================
# Config
# ============================

JOB_A = {"id": 1, "owner": "alice", "name": "train", "status": "running"}
JOB_B = {"id": 2, "owner": "alice", "name": "eval", "status": "done"}
JOB_C = {"id": 3, "owner": "bob", "name": "Train-big", "status": "queued"}
OK = {"ok": True}

# ============================
# Helpers
# ============================


def reply(worker, op, body):
    worker.replies[op] = [body]


def last_request(worker):
    return worker.requests[-1]


@pytest.fixture
def docs_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "DOCS_DIR", tmp_path)
    (tmp_path / "usage.md").write_text("# Using saig-job\n\nBody one.\n")
    (tmp_path / "glossary.md").write_text("Glossary without a heading\n")
    (tmp_path / "notes.txt").write_text("# not a doc\n")
    return tmp_path


# ============================
# HTTP handlers
# ============================


def test_list_jobs_asks_daemon_for_all_rows_of_caller(make_client, worker):
    reply(worker, "status", {"ok": True, "jobs": [JOB_A, JOB_B, JOB_C]})
    response = make_client().get("/api/jobs")
    assert response.status_code == 200
    assert last_request(worker) == {"op": "status", "all": False, "limit": None}
    assert response.json()["jobs"] == [JOB_A, JOB_B, JOB_C]


def test_list_jobs_all_flag_is_passed_to_daemon(make_client, worker):
    reply(worker, "status", {"ok": True, "jobs": []})
    make_client(ADMIN_SESSION).get("/api/jobs?all=1")
    assert last_request(worker)["all"] is True


def test_list_jobs_filters_by_status_and_text(make_client, worker):
    reply(worker, "status", {"ok": True, "jobs": [JOB_A, JOB_B, JOB_C]})
    jobs = make_client().get("/api/jobs?status=queued&q=TRAIN").json()["jobs"]
    assert [job["id"] for job in jobs] == [3]


def test_list_jobs_text_matches_id_and_owner(make_client, worker):
    reply(worker, "status", {"ok": True, "jobs": [JOB_A, JOB_B, JOB_C]})
    jobs = make_client().get("/api/jobs?q=bob").json()["jobs"]
    assert [job["id"] for job in jobs] == [3]
    jobs = make_client().get("/api/jobs?q=2").json()["jobs"]
    assert [job["id"] for job in jobs] == [2]


def test_queue_returns_daemon_rows(make_client, worker):
    reply(worker, "queue", {"ok": True, "jobs": [JOB_A]})
    assert make_client().get("/api/queue").json() == {"jobs": [JOB_A]}
    assert last_request(worker) == {"op": "queue"}


def test_get_job_returns_full_row(make_client, worker):
    row = {**JOB_A, "vram": 4, "spec": {"command": "python"}}
    reply(worker, "job", {"ok": True, "job": row})
    response = make_client().get("/api/jobs/1")
    assert response.json() == {"job": row}
    assert last_request(worker) == {"op": "job", "id": 1}


def test_submit_sends_spec_and_workdir_and_adds_job_id(make_client, worker):
    reply(worker, "submit", {"ok": True, "id": 7, "name": "train"})
    body = {"spec": {"command": "python x.py", "vram": 4}, "workdir": "/home/alice/proj"}
    response = make_client().post("/api/jobs", json=body, headers={"X-CSRF-Token": "token"})
    assert response.json() == {"job_id": 7, "id": 7, "name": "train"}
    assert last_request(worker) == {"op": "submit", "spec": body["spec"], "workdir": body["workdir"]}


def test_check_sends_spec_and_returns_daemon_reply(make_client, worker):
    reply(worker, "check", {"ok": True, "spec": {"vram": 4}})
    body = {"spec": {"vram": 4}, "workdir": "/home/alice/proj"}
    response = make_client().post("/api/jobs/check", json=body)
    assert response.json() == {"spec": {"vram": 4}}
    assert last_request(worker)["op"] == "check"


def test_cancel_sends_job_id(make_client, worker):
    reply(worker, "cancel", OK)
    response = make_client().post("/api/jobs/1/cancel")
    assert response.status_code == 200
    assert last_request(worker) == {"op": "cancel", "id": 1}


def test_job_logs_pass_offset_and_return_text(make_client, worker):
    reply(worker, "logs", {"ok": True, "data": "hello\n", "offset": 6, "status": "running", "log_path": "/x"})
    response = make_client().get("/api/jobs/1/logs?offset=2")
    assert response.json() == {"text": "hello\n", "offset": 6}
    assert last_request(worker) == {"op": "logs", "id": 1, "offset": 2}


def test_gpu_returns_daemon_gpu_fields(make_client, worker):
    reply(worker, "gpu", {"ok": True, "free_gb": 27.0, "jobs_gb": 4.0})
    assert make_client().get("/api/gpu").json() == {"free_gb": 27.0, "jobs_gb": 4.0}


def test_gpu_history_sends_since(make_client, worker):
    reply(worker, "gpu_history", {"ok": True, "points": [{"t": 200.0, "seconds": 12.5}]})
    response = make_client().get("/api/gpu/history?since=150")
    assert response.json() == {"points": [{"t": 200.0, "seconds": 12.5}]}
    assert last_request(worker) == {"op": "gpu_history", "since": 150}


def test_limits_returns_limits_and_used(make_client, worker):
    body = {"limits": {"max_running": 2}, "used": {"queued": 1, "running": 0}}
    reply(worker, "limits", {"ok": True, **body})
    assert make_client().get("/api/limits").json() == body


def test_templates_return_job_yaml(make_client):
    assert make_client().get("/api/templates").json() == {"job_yaml": JOB_TEMPLATE}


def test_docs_list_uses_first_heading_as_title(make_client, docs_dir):
    pages = make_client().get("/api/docs").json()["pages"]
    assert pages == [
        {"slug": "glossary", "title": "glossary"},
        {"slug": "usage", "title": "Using saig-job"},
    ]


def test_doc_returns_markdown(make_client, docs_dir):
    response = make_client().get("/api/docs/usage")
    assert response.json() == {"markdown": "# Using saig-job\n\nBody one.\n"}


def test_doc_slug_not_in_list_is_not_found(make_client, docs_dir):
    response = make_client().get("/api/docs/notes")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_doc_traversal_slug_is_not_found(make_client, docs_dir):
    response = make_client().get("/api/docs/..%2Fsecret")
    assert response.status_code == 404


@pytest.mark.parametrize(
    ("message", "status", "code"),
    [
        ("There is no job 9. See your jobs with: saig-job status", 404, "not_found"),
        ("job 3 is already done. Nothing to cancel.", 400, "bad_request"),
        ("workdir must be inside your home folder", 400, "bad_request"),
    ],
)
def test_daemon_error_maps_to_status(make_client, worker, message, status, code):
    reply(worker, "cancel", {"ok": False, "error": message})
    response = make_client().post("/api/jobs/9/cancel")
    assert response.status_code == status
    assert response.json() == {"error": {"code": code, "message": message}}


def test_daemon_down_maps_to_502(make_client, worker):
    worker.down = True
    response = make_client().get("/api/gpu")
    assert response.status_code == 502
    assert response.json()["error"]["code"] == "daemon_down"


def test_unauthenticated_request_is_rejected(make_client, worker):
    response = make_client(session=None).get("/api/queue")
    assert response.status_code == 401
    assert worker.requests == []


def test_post_without_csrf_token_is_rejected(make_client, worker):
    response = make_client(enforce_csrf=True).post("/api/jobs/1/cancel")
    assert response.status_code == 403
    assert worker.requests == []


def test_admin_list_is_refused_for_regular_user(make_client, worker):
    response = make_client(USER_SESSION).get("/api/admin/jobs")
    assert response.status_code == 403
    assert worker.requests == []


def test_admin_list_asks_daemon_for_all_jobs(make_client, worker):
    reply(worker, "status", {"ok": True, "jobs": [JOB_A, JOB_C]})
    response = make_client(ADMIN_SESSION).get("/api/admin/jobs")
    assert response.json()["jobs"] == [JOB_A, JOB_C]
    assert last_request(worker) == {"op": "status", "all": True, "limit": None}


def test_admin_cancel_is_refused_for_regular_user(make_client, worker):
    response = make_client(USER_SESSION, enforce_csrf=False).post("/api/admin/jobs/3/cancel")
    assert response.status_code == 403
    assert worker.requests == []


def test_admin_cancel_sends_cancel_for_any_job(make_client, worker):
    reply(worker, "cancel", OK)
    response = make_client(ADMIN_SESSION).post("/api/admin/jobs/3/cancel")
    assert response.status_code == 200
    assert last_request(worker) == {"op": "cancel", "id": 3}
