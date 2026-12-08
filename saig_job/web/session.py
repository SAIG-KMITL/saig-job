from __future__ import annotations

import pwd
import secrets
import threading
import time
from collections import deque
from collections.abc import Callable, Hashable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field

from saig_job.core.config import WebConfig

# ============================
# Config
# ============================

TOKEN_BYTES = 32
SESSION_ENDED_CLOSE_CODE = 4401

# ============================
# Types
# ============================


@dataclass(frozen=True)
class SessionUser:
    name: str
    uid: int
    gid: int
    home: str
    shell: str
    is_admin: bool
    pw: pwd.struct_passwd

    @classmethod
    def from_pw(cls, pw: pwd.struct_passwd, is_admin: bool) -> SessionUser:
        return cls(pw.pw_name, pw.pw_uid, pw.pw_gid, pw.pw_dir, pw.pw_shell, is_admin, pw)


Closer = Callable[[], None]


@dataclass
class Session:
    id: str
    csrf: str
    user: SessionUser
    created: float
    last_seen: float
    closers: set[Closer] = field(default_factory=set)
    lock: threading.Lock = field(default_factory=threading.Lock, repr=False, compare=False)

    def add_closer(self, closer: Closer) -> Callable[[], None]:
        with self.lock:
            self.closers.add(closer)
        return lambda: self._discard_closer(closer)

    def close_all(self) -> None:
        with self.lock:
            closers = list(self.closers)
            self.closers.clear()
        for closer in closers:
            closer()

    def _discard_closer(self, closer: Closer) -> None:
        with self.lock:
            self.closers.discard(closer)


Clock = Callable[[], float]
CloseHook = Callable[[Session], None]

# ============================
# Helpers
# ============================


def new_token() -> str:
    return secrets.token_urlsafe(TOKEN_BYTES)


def _noop(_: Session) -> None:
    return None


@contextmanager
def registered_closer(session: Session, closer: Closer) -> Iterator[None]:
    remove = session.add_closer(closer)
    try:
        yield
    finally:
        remove()


# ============================
# Session store
# ============================


class SessionStore:
    def __init__(self, cfg: WebConfig, *, clock: Clock = time.monotonic, on_close: CloseHook = _noop):
        self._idle_s = cfg.session_idle_s
        self._max_s = cfg.session_max_s
        self._clock = clock
        self.on_close = on_close
        self._lock = threading.Lock()
        self._items: dict[str, Session] = {}

    def create(self, pw: pwd.struct_passwd, is_admin: bool) -> Session:
        now = self._clock()
        session = Session(
            id=new_token(),
            csrf=new_token(),
            user=SessionUser.from_pw(pw, is_admin),
            created=now,
            last_seen=now,
        )
        with self._lock:
            self._items[session.id] = session
        return session

    def get(self, session_id: str) -> Session | None:
        now = self._clock()
        with self._lock:
            session = self._items.get(session_id)
            if session is None:
                return None
            if not self._expired(session, now):
                session.last_seen = now
                return session
            del self._items[session_id]
        self._end(session)
        return None

    def drop(self, session_id: str) -> None:
        with self._lock:
            session = self._items.pop(session_id, None)
        if session is not None:
            self._end(session)

    def sweep(self) -> int:
        now = self._clock()
        with self._lock:
            expired = [s for s in self._items.values() if self._expired(s, now)]
            for session in expired:
                del self._items[session.id]
        for session in expired:
            self._end(session)
        return len(expired)

    def _end(self, session: Session) -> None:
        session.close_all()
        self.on_close(session)

    def _expired(self, session: Session, now: float) -> bool:
        return now - session.last_seen > self._idle_s or now - session.created > self._max_s


class LoginLimiter:
    def __init__(self, max_fails: int, window_s: float, clock: Clock = time.monotonic):
        self._max_fails = max_fails
        self._window_s = window_s
        self._clock = clock
        self._lock = threading.Lock()
        self._fails: dict[Hashable, deque[float]] = {}

    def blocked(self, key: Hashable) -> bool:
        with self._lock:
            return len(self._prune(key)) >= self._max_fails

    def record_failure(self, key: Hashable) -> None:
        with self._lock:
            fails = self._prune(key)
            fails.append(self._clock())
            self._fails[key] = fails

    def retry_after(self, key: Hashable) -> float:
        with self._lock:
            fails = self._prune(key)
            if len(fails) < self._max_fails:
                return 0.0
            freed_at = fails[len(fails) - self._max_fails] + self._window_s
            return max(0.0, freed_at - self._clock())

    def reset(self, key: Hashable) -> None:
        with self._lock:
            self._fails.pop(key, None)

    def _prune(self, key: Hashable) -> deque[float]:
        fails = self._fails.get(key, deque())
        cutoff = self._clock() - self._window_s
        while fails and fails[0] <= cutoff:
            fails.popleft()
        if fails:
            self._fails[key] = fails
        else:
            self._fails.pop(key, None)
        return fails
