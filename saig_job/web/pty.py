import asyncio
import fcntl
import os
import signal
import struct
import subprocess
import termios
from collections import defaultdict
from contextlib import suppress
from typing import Any

from saig_job.accounts.identity import Identity, identity_for

# ============================
# Config
# ============================

MAX_SHELLS_PER_USER = 8
PATH_VALUE = "/usr/local/bin:/usr/bin:/bin"
TERM_NAME = "xterm-256color"
READ_CHUNK_BYTES = 65536
CLOSE_GRACE_S = 2.0
REAP_POLL_S = 0.05
PROC_DIR = "/proc"
# setsid makes the shell a session leader with the pty as its terminal, keeping the same pid.
SETSID_CMD = ("setsid", "--ctty")

# ============================
# Types
# ============================


class ShellLimitError(RuntimeError):
    pass


# ============================
# State
# ============================

_open_shells: defaultdict[int, int] = defaultdict(int)

# ============================
# Helpers
# ============================


def build_env(identity: Identity, lang: str | None) -> dict[str, str]:
    env = {
        "HOME": identity.home,
        "USER": identity.name,
        "LOGNAME": identity.name,
        "SHELL": identity.shell,
        "PATH": PATH_VALUE,
        "TERM": TERM_NAME,
    }
    if lang:
        env["LANG"] = lang
    return env


def session_pids(sid: int) -> list[int]:
    pids = []
    for name in os.listdir(PROC_DIR):
        if not name.isdigit():
            continue
        with suppress(OSError):
            with open(f"{PROC_DIR}/{name}/stat") as stat_file:
                fields = stat_file.read().rsplit(")", 1)[1].split()
            if fields[0] != "Z" and int(fields[3]) == sid:
                pids.append(int(name))
    return pids


def set_winsize(fd: int, cols: int, rows: int) -> None:
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))


def shell_command(identity: Identity) -> list[str]:
    return [*SETSID_CMD, identity.shell, "-l"]


def drop_args(identity: Identity, drop_privileges: bool) -> dict[str, Any]:
    if not drop_privileges:
        return {}
    return {"user": identity.uid, "group": identity.gid, "extra_groups": list(identity.groups)}


# ============================
# Shell process
# ============================


class ShellProcess:
    def __init__(self, proc: subprocess.Popen[bytes], fd: int, uid: int) -> None:
        self._proc = proc
        self.pid = proc.pid
        self._fd = fd
        self._uid = uid
        self._loop = asyncio.get_running_loop()
        self._output: asyncio.Queue[bytes] = asyncio.Queue()
        self._pending = bytearray()
        self._writer_armed = False
        self._returncode: int | None = None
        self._eof = False
        self._closed = False
        os.set_blocking(fd, False)
        self._loop.add_reader(fd, self._on_readable)

    async def read(self) -> bytes:
        if self._eof:
            return b""
        chunk = await self._output.get()
        if not chunk:
            self._eof = True
        return chunk

    def write(self, data: bytes) -> None:
        if self._closed:
            return
        self._pending.extend(data)
        self._flush()

    def resize(self, cols: int, rows: int) -> None:
        if not self._closed:
            set_winsize(self._fd, cols, rows)

    async def wait(self) -> int:
        while (code := self._poll_exit()) is None:
            await asyncio.sleep(REAP_POLL_S)
        return code

    async def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        self._loop.remove_reader(self._fd)
        self._disarm_writer()
        await asyncio.shield(self._teardown())

    async def _teardown(self) -> None:
        try:
            self._signal_session(signal.SIGHUP)
            await self._settle(CLOSE_GRACE_S)
            self._signal_session(signal.SIGKILL)
            await self.wait()
        finally:
            self._reap_now()
            os.close(self._fd)
            _open_shells[self._uid] -= 1

    def _reap_now(self) -> None:
        if self._returncode is not None:
            return
        self._signal_session(signal.SIGKILL)
        self._returncode = self._proc.wait()

    def _on_readable(self) -> None:
        try:
            data = os.read(self._fd, READ_CHUNK_BYTES)
        except BlockingIOError:
            return
        except OSError:
            data = b""
        if not data:
            self._loop.remove_reader(self._fd)
        self._output.put_nowait(data)

    def _flush(self) -> None:
        while self._pending:
            try:
                written = os.write(self._fd, self._pending)
            except BlockingIOError:
                self._arm_writer()
                return
            except OSError:
                self._pending.clear()
                break
            del self._pending[:written]
        self._disarm_writer()

    def _arm_writer(self) -> None:
        if not self._writer_armed:
            self._loop.add_writer(self._fd, self._flush)
            self._writer_armed = True

    def _disarm_writer(self) -> None:
        if self._writer_armed:
            self._loop.remove_writer(self._fd)
            self._writer_armed = False

    def _poll_exit(self) -> int | None:
        if self._returncode is None:
            self._returncode = self._proc.poll()
        return self._returncode

    async def _settle(self, timeout_s: float) -> None:
        deadline = self._loop.time() + timeout_s
        while (self._poll_exit() is None or session_pids(self.pid)) and self._loop.time() < deadline:
            await asyncio.sleep(REAP_POLL_S)

    def _signal_session(self, sig: signal.Signals) -> None:
        for pid in session_pids(self.pid):
            with suppress(ProcessLookupError):
                os.kill(pid, sig)


# ============================
# Main logic
# ============================


def spawn_shell(pw: Any, *, drop_privileges: bool = True, cols: int, rows: int) -> ShellProcess:
    uid = pw.pw_uid
    if _open_shells[uid] >= MAX_SHELLS_PER_USER:
        raise ShellLimitError(f"at most {MAX_SHELLS_PER_USER} shells per user")
    identity = identity_for(pw)
    master, slave = os.openpty()
    try:
        set_winsize(slave, cols, rows)
        proc = subprocess.Popen(
            shell_command(identity),
            stdin=slave,
            stdout=slave,
            stderr=slave,
            cwd=identity.home,
            env=build_env(identity, os.environ.get("LANG")),
            **drop_args(identity, drop_privileges),
        )
    except BaseException:
        os.close(master)
        raise
    finally:
        os.close(slave)
    _open_shells[uid] += 1
    return ShellProcess(proc, master, uid)
