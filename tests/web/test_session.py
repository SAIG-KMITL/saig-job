import pwd
import threading

from saig_job.core.config import WebConfig
from saig_job.web.session import LoginLimiter, SessionStore


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


def web_cfg(**overrides):
    values = dict(
        bind="127.0.0.1",
        port=1,
        tls_cert="c",
        tls_key="k",
        session_idle_s=60,
        session_max_s=600,
        login_max_fails=2,
        login_window_s=100,
        upload_chunk_mb=8,
        pam_service="login",
        min_uid=1000,
        deny_users=(),
    )
    values.update(overrides)
    return WebConfig(**values)


def fake_pw(name="alice"):
    return pwd.struct_passwd((name, "x", 1001, 1001, "", "/home/alice", "/bin/sh"))


def test_create_gives_unique_random_tokens():
    store = SessionStore(web_cfg())
    first = store.create(fake_pw(), is_admin=False)
    second = store.create(fake_pw(), is_admin=False)

    assert first.id != second.id
    assert first.csrf != first.id
    assert len(first.id) >= 40
    assert store.get(first.id).user.name == "alice"


def test_idle_session_expires_and_closes():
    clock = FakeClock()
    closed = []
    store = SessionStore(web_cfg(), clock=clock, on_close=lambda s: closed.append(s.id))
    session = store.create(fake_pw(), is_admin=False)

    clock.advance(59)
    assert store.get(session.id) is not None
    clock.advance(61)
    assert store.get(session.id) is None
    assert closed == [session.id]


def test_activity_keeps_session_alive_until_max_age():
    clock = FakeClock()
    store = SessionStore(web_cfg(), clock=clock)
    session = store.create(fake_pw(), is_admin=False)

    for _ in range(12):
        clock.advance(50)
        assert store.get(session.id) is not None
    clock.advance(50)
    assert store.get(session.id) is None


def test_drop_closes_once():
    closed = []
    store = SessionStore(web_cfg(), on_close=lambda s: closed.append(s.id))
    session = store.create(fake_pw(), is_admin=True)

    store.drop(session.id)
    store.drop(session.id)
    assert store.get(session.id) is None
    assert closed == [session.id]


def test_sweep_drops_only_expired():
    clock = FakeClock()
    closed = []
    store = SessionStore(web_cfg(), clock=clock, on_close=lambda s: closed.append(s.user.name))
    stale = store.create(fake_pw("old"), is_admin=False)
    clock.advance(30)
    fresh = store.create(fake_pw("new"), is_admin=False)
    clock.advance(40)

    assert store.sweep() == 1
    assert closed == ["old"]
    assert store.get(fresh.id) is not None
    assert store.get(stale.id) is None


def test_store_is_safe_across_threads():
    store = SessionStore(web_cfg())
    ids = []

    def worker():
        for _ in range(200):
            ids.append(store.create(fake_pw(), is_admin=False).id)

    threads = [threading.Thread(target=worker) for _ in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert len(set(ids)) == 800
    assert all(store.get(session_id) is not None for session_id in ids)


def test_limiter_blocks_after_max_fails_and_recovers_after_window():
    clock = FakeClock()
    limiter = LoginLimiter(max_fails=2, window_s=100, clock=clock)
    key = ("10.0.0.1", "alice")

    limiter.record_failure(key)
    assert not limiter.blocked(key)
    limiter.record_failure(key)
    assert limiter.blocked(key)
    assert not limiter.blocked(("10.0.0.1", "bob"))

    clock.advance(101)
    assert not limiter.blocked(key)


def test_limiter_reset_clears_failures():
    limiter = LoginLimiter(max_fails=1, window_s=100)
    key = ("10.0.0.1", "alice")
    limiter.record_failure(key)
    assert limiter.blocked(key)

    limiter.reset(key)
    assert not limiter.blocked(key)


def test_retry_after_counts_down_until_oldest_failure_expires():
    now = [0.0]
    limiter = LoginLimiter(2, 300, clock=lambda: now[0])
    limiter.record_failure("key")
    now[0] = 100.0
    limiter.record_failure("key")

    now[0] = 100.0
    assert limiter.retry_after("key") == 200.0
    now[0] = 250.0
    assert limiter.retry_after("key") == 50.0
    now[0] = 300.0
    assert limiter.retry_after("key") == 0.0
    assert not limiter.blocked("key")


def test_closers_run_once_on_drop_expiry_and_sweep():
    clock = FakeClock()
    store = SessionStore(web_cfg(session_idle_s=60), clock=clock)
    calls = []
    dropped = store.create(fake_pw("alice"), is_admin=False)
    expired = store.create(fake_pw("bob"), is_admin=False)
    dropped.add_closer(lambda: calls.append("drop"))
    expired.add_closer(lambda: calls.append("expire"))

    store.drop(dropped.id)
    clock.advance(61)
    store.sweep()
    store.drop(dropped.id)

    assert calls == ["drop", "expire"]


def test_removed_closer_does_not_run():
    store = SessionStore(web_cfg())
    session = store.create(fake_pw("alice"), is_admin=False)
    calls = []
    remove = session.add_closer(lambda: calls.append("closed"))

    remove()
    store.drop(session.id)

    assert calls == []
