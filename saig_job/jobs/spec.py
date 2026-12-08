from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from saig_job.accounts.users import limits_for, resolve_mounts, user_home, user_job_root
from saig_job.core.config import Config, format_duration, parse_duration
from saig_job.jobs.notebook import NOTEBOOK_SUFFIX, notebook_command

# ============================
# Config
# ============================

NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,62}")

SPEC_KEYS = frozenset({"name", "command", "notebook", "vram", "cpus", "mem", "timeout", "mounts", "env"})
IMAGE_KEY = "image"
IMAGE_ERROR = "image is set by the admin in the config; remove the image line"
FAKE_SPEC_KEYS = frozenset({"fake_duration_s"})


# ============================
# Types
# ============================


class SpecError(ValueError):
    pass


# ============================
# Helpers
# ============================


def fmt(value: float) -> str:
    return f"{value:g}"


def _number(value: Any, key: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as err:
        raise SpecError(f"{key} must be a number, got {value!r}") from err
    if number <= 0:
        raise SpecError(f"{key} must be above 0, got {fmt(number)}")
    return number


def _name(raw: dict[str, Any], workdir: str) -> str:
    name = str(raw.get("name") or Path(workdir).name)
    if NAME_RE.fullmatch(name) is None:
        raise SpecError(
            f"name {name!r} may use letters, digits, '.', '_' and '-', and must start with a letter or digit"
        )
    return name


def _command(raw: dict[str, Any]) -> str:
    command = raw.get("command")
    if not isinstance(command, str) or not command.strip():
        raise SpecError("command is required, for example command: python train.py")
    return command


def _notebook(raw: dict[str, Any], workdir: Path) -> str:
    value = raw["notebook"]
    if not isinstance(value, str) or not value.endswith(NOTEBOOK_SUFFIX):
        raise SpecError("notebook must be a .ipynb file, for example notebook: train.ipynb")
    path = Path(value)
    if path.is_absolute() or ".." in path.parts:
        raise SpecError("notebook must be a path inside this folder, like train.ipynb or nb/train.ipynb")
    if not (workdir / path).is_file():
        raise SpecError(f"notebook {value} not found in {workdir}")
    return value


def _run_target(raw: dict[str, Any], workdir: Path) -> dict[str, Any]:
    has_command = raw.get("command") is not None
    has_notebook = raw.get("notebook") is not None
    if has_command and has_notebook:
        raise SpecError("set command or notebook, not both")
    if has_notebook:
        path = _notebook(raw, workdir)
        return {"notebook": path, "command": notebook_command(path)}
    if not has_command:
        raise SpecError("set command or notebook, for example notebook: train.ipynb")
    return {"command": _command(raw)}


def _vram(raw: dict[str, Any], user: str, cfg: Config) -> float:
    if "vram" not in raw:
        raise SpecError("vram is required, in GB, for example vram: 12")
    vram = _number(raw["vram"], "vram")
    card_gb = cfg.gpu_total_gb - cfg.gpu_reserve_gb
    if vram > card_gb:
        raise SpecError(f"vram {fmt(vram)} is above the {fmt(cfg.gpu_total_gb)} GB card; use {fmt(card_gb)} or less")
    user_gb = limits_for(user, cfg).max_vram_gb
    if vram > user_gb:
        raise SpecError(f"vram {fmt(vram)} is above your limit of {fmt(user_gb)} GB; use {fmt(user_gb)} or less")
    return vram


def _timeout(raw: dict[str, Any], user: str, cfg: Config) -> int:
    try:
        seconds = parse_duration(raw.get("timeout", cfg.defaults.timeout_s))
    except ValueError as err:
        raise SpecError(str(err)) from err
    max_s = limits_for(user, cfg).max_timeout_s
    if seconds > max_s:
        limit = format_duration(max_s)
        raise SpecError(f"timeout {format_duration(seconds)} is above your limit of {limit}; use {limit} or less")
    return seconds


def _mounts(raw: dict[str, Any], user: str, cfg: Config) -> list[str]:
    mounts = raw.get("mounts", [])
    if not isinstance(mounts, list) or not all(isinstance(item, str) for item in mounts):
        raise SpecError('mounts must be a list of text entries, like ["datasets:/data:ro"]')
    try:
        resolve_mounts(user, mounts, cfg)
    except ValueError as err:
        raise SpecError(str(err)) from err
    return mounts


def _env(raw: dict[str, Any]) -> dict[str, str]:
    env = raw.get("env", {})
    if not isinstance(env, dict):
        raise SpecError("env must be a mapping, like env: {WANDB_MODE: offline}")
    return {str(key): str(value) for key, value in env.items()}


def _allowed_keys(cfg: Config) -> frozenset[str]:
    if cfg.runner_backend == "fake":
        return SPEC_KEYS | FAKE_SPEC_KEYS
    return SPEC_KEYS


def _checked_workdir(workdir: str, user: str, cfg: Config) -> str:
    path = Path(workdir).resolve()
    if not path.is_dir():
        raise SpecError(f"workdir is not a folder: {workdir}")
    allowed = (user_home(user), user_job_root(user, cfg))
    if not any(path.is_relative_to(root) for root in allowed):
        raise SpecError("workdir must be inside your home folder or your saig-job folder")
    return str(path)


# ============================
# Main logic
# ============================


def normalize_spec(raw: Any, user: str, cfg: Config, workdir: str) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise SpecError("the job must be a set of fields, like command: and vram:")
    if IMAGE_KEY in raw:
        raise SpecError(IMAGE_ERROR)
    allowed = _allowed_keys(cfg)
    unknown = sorted(set(raw) - allowed)
    if unknown:
        raise SpecError(f"unknown field {', '.join(unknown)}; allowed fields are {', '.join(sorted(allowed))}")
    checked_workdir = _checked_workdir(workdir, user, cfg)
    spec: dict[str, Any] = {
        "name": _name(raw, workdir),
        **_run_target(raw, Path(checked_workdir)),
        "vram": _vram(raw, user, cfg),
        "cpus": _number(raw.get("cpus", cfg.defaults.cpus), "cpus"),
        "mem_gb": _number(raw.get("mem", cfg.defaults.mem_gb), "mem"),
        "timeout_s": _timeout(raw, user, cfg),
        "mounts": _mounts(raw, user, cfg),
        "env": _env(raw),
        "workdir": checked_workdir,
    }
    if "fake_duration_s" in raw:
        spec["fake_duration_s"] = _number(raw["fake_duration_s"], "fake_duration_s")
    return spec
