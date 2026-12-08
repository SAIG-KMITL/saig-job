from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

# ============================
# Config
# ============================

DEFAULTS: dict[str, Any] = {
    "state_dir": "~/.local/state/saig-job",
    "gpu_total_gb": 32.0,
    "gpu_reserve_gb": 1.0,
    "gpu_backend": "nvidia-smi",
    "on_busy_cmd": "",
    "on_free_cmd": "",
    "inference_health_cmd": "",
    "inference_vram_gb": 28.5,
    "idle_grace_s": 60.0,
    "fairshare_halflife_s": 3600.0,
    "watchdog_factor": 1.05,
    "runner_backend": "docker",
    "jobs_root": "/srv/saig-jobs",
    "defaults": {"image": "python:3.12", "cpus": 1.0, "mem_gb": 8.0, "timeout_s": "4h"},
    "default_limits": {"max_running": 2, "max_queued": 20, "max_vram_gb": 31.0, "max_timeout_s": "24h"},
    "web": {
        "bind": "0.0.0.0",
        "port": 8443,
        "tls_cert": "/etc/saig-job/tls/cert.pem",
        "tls_key": "/etc/saig-job/tls/key.pem",
        "session_idle_s": 3600,
        "session_max_s": 43200,
        "login_max_fails": 5,
        "login_window_s": 300,
        "upload_chunk_mb": 8,
        "pam_service": "login",
        "min_uid": 1000,
        "deny_users": [],
    },
}
SOCKET_NAME = "saig-job.sock"
CONFIG_ENV = "SAIG_JOB_CONFIG"
USER_CONFIG = Path.home() / ".config" / "saig-job" / "config.yaml"
SYSTEM_CONFIG = Path("/etc/saig-job/config.yaml")
EXTRA_TOP_LEVEL_KEYS = ("socket_path", "admins", "users", "mount_allowlist")
TOP_LEVEL_KEYS = frozenset(DEFAULTS) | frozenset(EXTRA_TOP_LEVEL_KEYS)
GPU_BACKENDS = ("nvidia-smi", "fake")
RUNNER_BACKENDS = ("docker", "fake")
JOB_DEFAULT_KEYS = frozenset(DEFAULTS["defaults"])
LIMIT_KEYS = frozenset(DEFAULTS["default_limits"])
WEB_KEYS = frozenset(DEFAULTS["web"])
DURATION_PATTERN = re.compile(r"^\s*(\d+)\s*([smh]?)\s*$")
SECONDS_PER_MINUTE = 60
SECONDS_PER_HOUR = 3600
MAX_PORT = 65535
MIN_UID_FLOOR = 1
MIB = 1024 * 1024
DURATION_UNIT_S = {"": 1, "s": 1, "m": SECONDS_PER_MINUTE, "h": SECONDS_PER_HOUR}

# ============================
# Types
# ============================


@dataclass(frozen=True)
class JobDefaults:
    image: str
    cpus: float
    mem_gb: float
    timeout_s: int


@dataclass(frozen=True)
class UserLimits:
    max_running: int
    max_queued: int
    max_vram_gb: float
    max_timeout_s: int


@dataclass(frozen=True)
class WebConfig:
    bind: str
    port: int
    tls_cert: Path
    tls_key: Path
    session_idle_s: float
    session_max_s: float
    login_max_fails: int
    login_window_s: float
    upload_chunk_mb: float
    pam_service: str
    min_uid: int
    deny_users: tuple[str, ...]


@dataclass(frozen=True)
class Config:
    state_dir: Path
    socket_path: Path
    gpu_total_gb: float
    gpu_reserve_gb: float
    gpu_backend: str
    on_busy_cmd: str
    on_free_cmd: str
    inference_health_cmd: str
    inference_vram_gb: float
    idle_grace_s: float
    fairshare_halflife_s: float
    watchdog_factor: float
    defaults: JobDefaults
    admins: tuple[str, ...]
    users: dict[str, UserLimits]
    default_limits: UserLimits
    mount_allowlist: dict[str, str]
    jobs_root: Path
    runner_backend: str
    web: WebConfig

# ============================
# Helpers
# ============================


def parse_duration(value: str | int) -> int:
    if isinstance(value, bool):
        raise ValueError(f"bad duration {value!r}")
    if isinstance(value, int):
        seconds = value
    else:
        match = DURATION_PATTERN.match(str(value))
        if match is None:
            raise ValueError(f"bad duration {value!r}; use a value like 30m, 4h or 90s")
        seconds = int(match.group(1)) * DURATION_UNIT_S[match.group(2)]
    if seconds <= 0:
        raise ValueError(f"duration must be positive: {value!r}")
    return seconds


def format_duration(seconds: int) -> str:
    units = (("hour", SECONDS_PER_HOUR), ("minute", SECONDS_PER_MINUTE), ("second", 1))
    parts = []
    rest = seconds
    for name, size in units:
        count, rest = divmod(rest, size)
        if count:
            parts.append(f"{count} {name}{'' if count == 1 else 's'}")
    return " ".join(parts) or "0 seconds"


def _reject_unknown(values: dict[str, Any], allowed: frozenset[str] | tuple[str, ...], where: str) -> None:
    unknown = sorted(set(values) - set(allowed))
    if unknown:
        raise ValueError(f"unknown {where} key(s): {', '.join(unknown)}")


def _choice(value: Any, options: tuple[str, ...], key: str) -> str:
    if value not in options:
        raise ValueError(f"{key} must be one of {', '.join(options)}; got {value!r}")
    return str(value)


def _positive(value: Any, key: str) -> float:
    number = float(value)
    if number <= 0:
        raise ValueError(f"{key} must be greater than 0; got {value!r}")
    return number


def _non_negative(value: Any, key: str) -> float:
    number = float(value)
    if number < 0:
        raise ValueError(f"{key} must be 0 or more; got {value!r}")
    return number


def _expand(value: Any) -> Path:
    return Path(str(value)).expanduser()


def _limits(values: dict[str, Any]) -> UserLimits:
    _reject_unknown(values, LIMIT_KEYS, "limits")
    return UserLimits(
        max_running=int(values["max_running"]),
        max_queued=int(values["max_queued"]),
        max_vram_gb=_positive(values["max_vram_gb"], "max_vram_gb"),
        max_timeout_s=parse_duration(values["max_timeout_s"]),
    )


def _port(value: Any, key: str) -> int:
    number = int(value)
    if not 0 < number <= MAX_PORT:
        raise ValueError(f"{key} must be between 1 and {MAX_PORT}; got {value!r}")
    return number


def _min_uid(value: Any, key: str) -> int:
    number = int(value)
    if number < MIN_UID_FLOOR:
        raise ValueError(f"{key} must be at least {MIN_UID_FLOOR}; got {value!r}")
    return number


def _web(values: dict[str, Any]) -> WebConfig:
    _reject_unknown(values, WEB_KEYS, "web")
    return WebConfig(
        bind=str(values["bind"]),
        port=_port(values["port"], "web.port"),
        tls_cert=_expand(values["tls_cert"]),
        tls_key=_expand(values["tls_key"]),
        session_idle_s=_positive(values["session_idle_s"], "web.session_idle_s"),
        session_max_s=_positive(values["session_max_s"], "web.session_max_s"),
        login_max_fails=int(_positive(values["login_max_fails"], "web.login_max_fails")),
        login_window_s=_positive(values["login_window_s"], "web.login_window_s"),
        upload_chunk_mb=_positive(values["upload_chunk_mb"], "web.upload_chunk_mb"),
        pam_service=str(values["pam_service"]),
        min_uid=_min_uid(values["min_uid"], "web.min_uid"),
        deny_users=tuple(str(name) for name in values["deny_users"]),
    )


def _job_defaults(values: dict[str, Any]) -> JobDefaults:
    _reject_unknown(values, JOB_DEFAULT_KEYS, "defaults")
    return JobDefaults(
        image=str(values["image"]),
        cpus=_positive(values["cpus"], "defaults.cpus"),
        mem_gb=_positive(values["mem_gb"], "defaults.mem_gb"),
        timeout_s=parse_duration(values["timeout_s"]),
    )

# ============================
# Main logic
# ============================


def load_config(path: Path) -> Config:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    if not isinstance(raw, dict):
        raise ValueError(f"{path}: top level must be a mapping")
    _reject_unknown(raw, TOP_LEVEL_KEYS, "config")

    values = {**DEFAULTS, **raw}
    state_dir = _expand(values["state_dir"])
    gpu_total_gb = _positive(values["gpu_total_gb"], "gpu_total_gb")
    gpu_reserve_gb = _non_negative(values["gpu_reserve_gb"], "gpu_reserve_gb")
    if gpu_reserve_gb >= gpu_total_gb:
        raise ValueError("gpu_reserve_gb must be less than gpu_total_gb")

    limits_base = {**DEFAULTS["default_limits"], **(raw.get("default_limits") or {})}
    users = {
        name: _limits({**limits_base, **(override or {})})
        for name, override in (raw.get("users") or {}).items()
    }

    return Config(
        state_dir=state_dir,
        socket_path=_expand(raw["socket_path"]) if "socket_path" in raw else state_dir / SOCKET_NAME,
        gpu_total_gb=gpu_total_gb,
        gpu_reserve_gb=gpu_reserve_gb,
        gpu_backend=_choice(values["gpu_backend"], GPU_BACKENDS, "gpu_backend"),
        on_busy_cmd=str(values["on_busy_cmd"]),
        on_free_cmd=str(values["on_free_cmd"]),
        inference_health_cmd=str(values["inference_health_cmd"]),
        inference_vram_gb=_non_negative(values["inference_vram_gb"], "inference_vram_gb"),
        idle_grace_s=_non_negative(values["idle_grace_s"], "idle_grace_s"),
        fairshare_halflife_s=_positive(values["fairshare_halflife_s"], "fairshare_halflife_s"),
        watchdog_factor=_positive(values["watchdog_factor"], "watchdog_factor"),
        defaults=_job_defaults({**DEFAULTS["defaults"], **(raw.get("defaults") or {})}),
        admins=tuple(str(name) for name in raw.get("admins") or ()),
        users=users,
        default_limits=_limits(limits_base),
        mount_allowlist={str(name): str(_expand(host)) for name, host in (raw.get("mount_allowlist") or {}).items()},
        jobs_root=_expand(values["jobs_root"]),
        runner_backend=_choice(values["runner_backend"], RUNNER_BACKENDS, "runner_backend"),
        web=_web({**DEFAULTS["web"], **(raw.get("web") or {})}),
    )


def config_path(arg: Path | None) -> Path:
    if arg is not None:
        return arg
    if os.environ.get(CONFIG_ENV):
        return Path(os.environ[CONFIG_ENV])
    # Non-login shells (ssh host cmd, cron) skip /etc/profile.d, so fall back to the installed config
    return USER_CONFIG if USER_CONFIG.exists() else SYSTEM_CONFIG
