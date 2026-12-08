from __future__ import annotations

import json
import socket
from pathlib import Path
from typing import Any

# ============================
# Config
# ============================

SOCKET_TIMEOUT_S = 30.0
NO_REPLY_TEXT = "saig-jobd closed the connection without answering. Check its log: journalctl -u saig-jobd -n 20"

# ============================
# Types
# ============================


class DaemonDown(Exception):
    pass


# ============================
# Main logic
# ============================


def request(socket_path: Path, req: dict[str, Any], timeout: float = SOCKET_TIMEOUT_S) -> dict[str, Any]:
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
            conn.settimeout(timeout)
            conn.connect(str(socket_path))
            conn.sendall(json.dumps(req).encode() + b"\n")
            with conn.makefile("rb") as reader:
                reply = reader.readline()
    except (FileNotFoundError, ConnectionRefusedError) as err:
        raise DaemonDown(
            f"saig-jobd is not running (no socket at {socket_path}); start the daemon and try again"
        ) from err
    except OSError as err:
        raise DaemonDown(f"saig-jobd did not answer on {socket_path}: {err}") from err
    if not reply:
        raise DaemonDown(NO_REPLY_TEXT)
    return json.loads(reply)
