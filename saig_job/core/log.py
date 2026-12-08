from __future__ import annotations

import colorsys
import logging
import os
import sys
import threading
from typing import IO

# ============================
# Config
# ============================

ROOT_NAME = "saig_job"
LEVEL_ENV = "SAIG_JOB_LOG_LEVEL"
DEFAULT_LEVEL = "INFO"
NO_COLOR_ENV = "NO_COLOR"
TIME_FORMAT = "%Y-%m-%d %H:%M:%S"
FNV_OFFSET_BASIS = 0x811C9DC5
FNV_PRIME = 0x01000193
FNV_MASK = 0xFFFFFFFF
HUE_STEPS = 360
PASTEL_SATURATION = 0.55
PASTEL_LIGHTNESS = 0.8
RGB_MAX = 255
RESET = "\x1b[0m"

# ============================
# State
# ============================

_setup_lock = threading.Lock()

# ============================
# Helpers
# ============================


def _fnv1a(text: str) -> int:
    value = FNV_OFFSET_BASIS
    for byte in text.encode("utf-8"):
        value = ((value ^ byte) * FNV_PRIME) & FNV_MASK
    return value


def category_rgb(category: str) -> tuple[int, int, int]:
    hue = (_fnv1a(category) % HUE_STEPS) / HUE_STEPS
    red, green, blue = colorsys.hls_to_rgb(hue, PASTEL_LIGHTNESS, PASTEL_SATURATION)
    return round(red * RGB_MAX), round(green * RGB_MAX), round(blue * RGB_MAX)


def _use_color(stream: IO[str]) -> bool:
    return stream.isatty() and not os.environ.get(NO_COLOR_ENV)


class _CategoryFormatter(logging.Formatter):
    def __init__(self, color: bool) -> None:
        super().__init__()
        self._color = color

    def format(self, record: logging.LogRecord) -> str:
        category = record.name.removeprefix(f"{ROOT_NAME}.")
        if self._color:
            red, green, blue = category_rgb(category)
            category = f"\x1b[38;2;{red};{green};{blue}m{category}{RESET}"
        message = record.getMessage()
        if record.exc_info:
            message = f"{message}\n{self.formatException(record.exc_info)}"
        timestamp = self.formatTime(record, TIME_FORMAT)
        return f"{timestamp} {record.levelname:<8} [{category}] {message}"


def _ensure_handler() -> None:
    with _setup_lock:
        root = logging.getLogger(ROOT_NAME)
        if root.handlers:
            return
        handler = logging.StreamHandler(sys.stderr)
        handler.setFormatter(_CategoryFormatter(_use_color(sys.stderr)))
        root.addHandler(handler)
        root.setLevel(os.environ.get(LEVEL_ENV, DEFAULT_LEVEL))
        root.propagate = False


# ============================
# Main logic
# ============================


def get_logger(category: str) -> logging.Logger:
    _ensure_handler()
    return logging.getLogger(f"{ROOT_NAME}.{category}")
