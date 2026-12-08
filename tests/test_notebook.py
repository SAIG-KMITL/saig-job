import os
import pwd
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

import saig_job.accounts.users as users
import saig_job.daemon.service as daemon_service
import saig_job.jobs.spec as job_spec
from saig_job.core.config import JobDefaults, UserLimits
from saig_job.cli import commands as cli_commands
from saig_job.cli import format as cli_format
from saig_job.jobs.notebook import NOTEBOOK_SUFFIX, RUN_SCRIPT, SCRIPT_NAME, notebook_command
from saig_job.jobs.spec import SpecError, normalize_spec
from saig_job.runtime.runner import build_run_command

USER = "alice"
LIMITS = UserLimits(max_running=2, max_queued=20, max_vram_gb=31.0, max_timeout_s=86400)
DEFAULTS = SimpleNamespace(image="base:latest", cpus=1.0, mem_gb=4.0, timeout_s=3600)
NOTEBOOK = "train.ipynb"
OWNER = pwd.getpwuid(os.getuid()).pw_name


@pytest.fixture
def cfg(tmp_path):
    return SimpleNamespace(
        runner_backend="docker",
        defaults=JobDefaults(image="ubuntu:24.04", cpus=1.0, mem_gb=8.0, timeout_s=14400),
        gpu_total_gb=32.0,
        gpu_reserve_gb=1.0,
        users={},
        default_limits=LIMITS,
        mount_allowlist={},
        jobs_root=tmp_path / "jobs",
    )


@pytest.fixture
def project(tmp_path, monkeypatch):
    home = tmp_path / "home" / USER
    folder = home / "proj"
    folder.mkdir(parents=True)
    monkeypatch.setattr(job_spec, "user_home", lambda user: home.resolve())
    monkeypatch.setattr(daemon_service, "user_home", lambda user: home.resolve())
    monkeypatch.setattr(users, "user_home", lambda user: home.resolve())
    return folder


def normalize(raw, cfg, workdir):
    return normalize_spec(raw, USER, cfg, str(workdir))


def notebook_job(**extra):
    return {"notebook": NOTEBOOK, "vram": 4, **extra}


def test_notebook_spec_becomes_command_list_ending_with_path(cfg, project):
    (project / NOTEBOOK).write_text("{}")
    spec = normalize(notebook_job(), cfg, project)
    assert spec["notebook"] == NOTEBOOK
    assert spec["command"] == notebook_command(NOTEBOOK)
    assert spec["command"][-1] == NOTEBOOK


def test_notebook_in_subfolder_is_accepted(cfg, project):
    (project / "nb").mkdir()
    (project / "nb" / NOTEBOOK).write_text("{}")
    assert normalize(notebook_job(notebook="nb/train.ipynb"), cfg, project)["notebook"] == "nb/train.ipynb"


def test_command_spec_has_no_notebook_key(cfg, project):
    spec = normalize({"command": "echo hi", "vram": 4}, cfg, project)
    assert spec["command"] == "echo hi"
    assert "notebook" not in spec


def test_neither_command_nor_notebook_is_rejected(cfg, project):
    with pytest.raises(SpecError) as err:
        normalize({"vram": 4}, cfg, project)
    assert str(err.value) == "set command or notebook, for example notebook: train.ipynb"


def test_command_and_notebook_together_are_rejected(cfg, project):
    (project / NOTEBOOK).write_text("{}")
    with pytest.raises(SpecError) as err:
        normalize(notebook_job(command="echo hi"), cfg, project)
    assert str(err.value) == "set command or notebook, not both"


@pytest.mark.parametrize("name", ["train.py", "train", "train.ipynb.txt"])
def test_wrong_suffix_is_rejected(cfg, project, name):
    (project / name).write_text("{}")
    with pytest.raises(SpecError) as err:
        normalize(notebook_job(notebook=name), cfg, project)
    assert str(err.value) == "notebook must be a .ipynb file, for example notebook: train.ipynb"


def test_non_text_notebook_is_rejected(cfg, project):
    with pytest.raises(SpecError, match="must be a .ipynb file"):
        normalize(notebook_job(notebook=5), cfg, project)


@pytest.mark.parametrize("name", ["/etc/train.ipynb", "../train.ipynb", "nb/../../train.ipynb"])
def test_path_outside_folder_is_rejected(cfg, project, name):
    with pytest.raises(SpecError) as err:
        normalize(notebook_job(notebook=name), cfg, project)
    assert str(err.value) == "notebook must be a path inside this folder, like train.ipynb or nb/train.ipynb"


def test_missing_notebook_is_rejected(cfg, project):
    with pytest.raises(SpecError) as err:
        normalize(notebook_job(), cfg, project)
    assert str(err.value) == f"notebook {NOTEBOOK} not found in {project.resolve()}"


def test_notebook_folder_is_not_a_file(cfg, project):
    (project / NOTEBOOK).mkdir()
    with pytest.raises(SpecError, match="not found in"):
        normalize(notebook_job(), cfg, project)


def test_build_run_command_ends_with_notebook_script_and_path(tmp_path):
    job = {"id": 9, "owner": OWNER, "command": notebook_command(NOTEBOOK)}
    cmd = build_run_command(job, tmp_path, [], DEFAULTS, "saigjob-9")
    assert cmd[-5:] == ["bash", "-c", RUN_SCRIPT, SCRIPT_NAME, NOTEBOOK]


def test_run_script_has_valid_bash_syntax():
    result = subprocess.run(["bash", "-n", "-c", RUN_SCRIPT], capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr


def test_run_script_installs_requirements_and_nbconvert():
    assert "requirements.txt" in RUN_SCRIPT
    assert "nbconvert" in RUN_SCRIPT


def test_job_template_is_notebook_first_and_valid_yaml():
    data = yaml.safe_load(cli_commands.JOB_TEMPLATE)
    assert data["notebook"] == NOTEBOOK
    assert data["vram"] == 4
    assert "command" not in data
    assert NOTEBOOK_SUFFIX in cli_commands.JOB_TEMPLATE


def test_plan_lines_show_notebook_and_requirements_note(tmp_path):
    spec = {"vram": 4, "cpus": 1, "mem_gb": 8, "timeout_s": 3600, "workdir": str(tmp_path), "notebook": NOTEBOOK}
    lines = cli_format.plan_lines(spec, "/home/x", [])
    assert any("Notebook:" in line and NOTEBOOK in line and "installed first" not in line for line in lines)
    (tmp_path / "requirements.txt").write_text("numpy\n")
    lines = cli_format.plan_lines(spec, "/home/x", [])
    assert any("packages from requirements.txt installed first" in line for line in lines)


def test_plan_lines_skip_notebook_line_for_commands(tmp_path):
    spec = {"vram": 4, "cpus": 1, "mem_gb": 8, "timeout_s": 3600, "workdir": str(tmp_path), "command": "echo hi"}
    assert not any("Notebook:" in line for line in cli_format.plan_lines(spec, "/home/x", []))
