from __future__ import annotations

import os
import sys
from typing import TextIO

from saig_job.jobs.status import CANCELLED, DONE, FAILED, KILLED, QUEUED, RUNNING, TIMEOUT

# ============================
# Config
# ============================

STYLE_CODES = {
    "bold": "1",
    "dim": "2",
    "red": "31",
    "green": "32",
    "yellow": "33",
    "cyan": "36",
    "magenta": "35",
}
STATUS_STYLES = {
    QUEUED: "yellow",
    RUNNING: "cyan",
    DONE: "green",
    FAILED: "red",
    KILLED: "red",
    TIMEOUT: "red",
    CANCELLED: "magenta",
}
RESET = "\033[0m"
NO_COLOR_VAR = "NO_COLOR"
FORCE_COLOR_VAR = "FORCE_COLOR"

# ============================
# Helpers
# ============================


def enabled(stream: TextIO) -> bool:
    if NO_COLOR_VAR in os.environ:
        return False
    if FORCE_COLOR_VAR in os.environ:
        return True
    return stream.isatty()


def paint(text: str, style: str, stream: TextIO | None = None) -> str:
    target = sys.stdout if stream is None else stream
    if not style or not enabled(target):
        return text
    codes = ";".join(STYLE_CODES[name] for name in style.split())
    return f"\033[{codes}m{text}{RESET}"


def status_style(status: str) -> str:
    return STATUS_STYLES.get(status, "")
