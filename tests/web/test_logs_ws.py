import pytest
from starlette.websockets import WebSocketDisconnect

import saig_job.web.ws.logs as logs

# ============================
# Config
# ============================

CLOSE_POLICY_VIOLATION = 1008
CLOSE_BAD_ORIGIN = 4403
SAME_ORIGIN = {"origin": "http://testserver"}
BAD_ORIGIN = {"origin": "http://evil.example"}
JOB_DONE = {"ok": True, "job": {"id": 4, "status": "done", "exit_code": 0}}

# ============================
# Helpers
# ============================


def logs_reply(data, offset, status):
    return {"ok": True, "data": data, "offset": offset, "status": status, "log_path": "/x"}


@pytest.fixture(autouse=True)
def no_poll_wait(monkeypatch):
    monkeypatch.setattr(logs, "POLL_INTERVAL_S", 0)


def test_streams_chunks_then_end_with_status_and_exit_code(make_client, worker):
    worker.replies["logs"] = [logs_reply("a\n", 2, "running"), logs_reply("b\n", 4, "done")]
    worker.replies["job"] = [JOB_DONE]
    with make_client().websocket_connect("/ws/logs/4", headers=SAME_ORIGIN) as socket:
        assert socket.receive_json() == {"type": "chunk", "text": "a\n", "offset": 2}
        assert socket.receive_json() == {"type": "chunk", "text": "b\n", "offset": 4}
        assert socket.receive_json() == {"type": "end", "status": "done", "exit_code": 0}


def test_polls_with_growing_offset_and_skips_empty_chunks(make_client, worker):
    worker.replies["logs"] = [
        logs_reply("", 0, "running"),
        logs_reply("x", 1, "running"),
        logs_reply("", 1, "done"),
    ]
    worker.replies["job"] = [JOB_DONE]
    with make_client().websocket_connect("/ws/logs/4", headers=SAME_ORIGIN) as socket:
        assert socket.receive_json() == {"type": "chunk", "text": "x", "offset": 1}
        assert socket.receive_json() == {"type": "end", "status": "done", "exit_code": 0}
    log_requests = [req for req in worker.requests if req["op"] == "logs"]
    assert [req["offset"] for req in log_requests] == [0, 0, 1]


def test_end_reports_failed_job_exit_code(make_client, worker):
    worker.replies["logs"] = [logs_reply("oops\n", 5, "failed")]
    worker.replies["job"] = [{"ok": True, "job": {"id": 4, "status": "failed", "exit_code": 2}}]
    with make_client().websocket_connect("/ws/logs/4", headers=SAME_ORIGIN) as socket:
        assert socket.receive_json() == {"type": "chunk", "text": "oops\n", "offset": 5}
        assert socket.receive_json() == {"type": "end", "status": "failed", "exit_code": 2}


def test_unknown_job_closes_with_daemon_message(make_client, worker):
    worker.replies["logs"] = [{"ok": False, "error": "There is no job 4. See your jobs with: saig-job status"}]
    with (
        make_client().websocket_connect("/ws/logs/4", headers=SAME_ORIGIN) as socket,
        pytest.raises(WebSocketDisconnect) as closed,
    ):
        socket.receive_json()
    assert closed.value.code == CLOSE_POLICY_VIOLATION
    assert closed.value.reason.startswith("There is no job 4")


def test_daemon_down_closes_with_message(make_client, worker):
    worker.down = True
    with (
        make_client().websocket_connect("/ws/logs/4", headers=SAME_ORIGIN) as socket,
        pytest.raises(WebSocketDisconnect) as closed,
    ):
        socket.receive_json()
    assert closed.value.code == CLOSE_POLICY_VIOLATION
    assert "not reachable" in closed.value.reason


def test_offset_query_starts_reading_from_that_byte(make_client, worker):
    worker.replies["logs"] = [logs_reply("rest\n", 9, "done")]
    worker.replies["job"] = [JOB_DONE]
    with make_client().websocket_connect("/ws/logs/4?offset=5", headers=SAME_ORIGIN) as socket:
        assert socket.receive_json() == {"type": "chunk", "text": "rest\n", "offset": 9}
        assert socket.receive_json() == {"type": "end", "status": "done", "exit_code": 0}
    assert [req["offset"] for req in worker.requests if req["op"] == "logs"] == [5]


def test_bad_origin_closes_4403_without_polling_daemon(make_client, worker):
    worker.replies["logs"] = [logs_reply("secret\n", 7, "done")]
    with (
        make_client().websocket_connect("/ws/logs/4", headers=BAD_ORIGIN) as socket,
        pytest.raises(WebSocketDisconnect) as closed,
    ):
        socket.receive_json()
    assert closed.value.code == CLOSE_BAD_ORIGIN
    assert [req for req in worker.requests if req["op"] == "logs"] == []
