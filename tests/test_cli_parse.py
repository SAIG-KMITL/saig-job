import argparse

import pytest

from saig_job.cli import CliError, build_run_spec, parse_args


def test_run_builds_spec_with_only_command_and_vram():
    args, tail = parse_args(["run", "--vram", "4", "--", "echo", "hi"])
    assert build_run_spec(args, tail) == {"command": "echo hi", "vram": 4.0}


def test_run_keeps_flags_after_separator():
    args, tail = parse_args(["run", "--vram", "4", "--", "ls", "-la"])
    assert tail == ["ls", "-la"]
    assert build_run_spec(args, tail)["command"] == "ls -la"


def test_run_passes_optional_fields():
    args, tail = parse_args(
        [
            "run",
            "--vram", "12",
            "--name", "x",
            "--timeout", "4h",
            "--mount", "datasets:/data:ro",
            "--env", "WANDB_MODE=offline",
            "--", "python", "train.py", "--epochs", "20",
        ]
    )
    assert build_run_spec(args, tail) == {
        "command": "python train.py --epochs 20",
        "vram": 12.0,
        "name": "x",
        "timeout": "4h",
        "mounts": ["datasets:/data:ro"],
        "env": {"WANDB_MODE": "offline"},
    }


def test_run_requires_vram():
    with pytest.raises(SystemExit):
        parse_args(["run", "--", "echo", "hi"])


def test_run_requires_command_after_separator():
    args, tail = parse_args(["run", "--vram", "4"])
    with pytest.raises(CliError):
        build_run_spec(args, tail)


def test_run_rejects_env_without_equals():
    with pytest.raises(SystemExit):
        parse_args(["run", "--vram", "4", "--env", "NOEQUALS", "--", "echo"])


def test_status_takes_no_command():
    args, tail = parse_args(["status", "--all"])
    assert isinstance(args, argparse.Namespace)
    assert args.command == "status"
    assert args.all is True
    assert tail == []


def test_no_arguments_prints_guide(capsys):
    from saig_job.cli import GUIDE, main

    assert main([]) == 0
    assert capsys.readouterr().out == GUIDE


def test_run_has_no_image_option():
    with pytest.raises(SystemExit):
        parse_args(["run", "--vram", "4", "--image", "my:1", "--", "echo", "hi"])


def test_submit_prints_job_id_log_path_and_follow_line(capsys, monkeypatch):
    from types import SimpleNamespace

    from saig_job import cli

    log_path = "/home/saigtest/saig-job-6.log"
    monkeypatch.setattr(cli, "send", lambda cfg, request: {"ok": True, "id": 6, "log_path": log_path})

    assert cli._submit(SimpleNamespace(), {"command": "echo hi", "vram": 4}) == 0

    assert capsys.readouterr().out == (
        "Submitted job 6\n"
        f"Log file:   {log_path}\n"
        "Follow it:  saig-job logs 6 -f\n"
    )


def test_logs_prints_log_file_header_to_stderr_and_data_to_stdout(capsys, monkeypatch):
    from types import SimpleNamespace

    from saig_job import cli

    pages = [{"ok": True, "data": "hello\n", "offset": 6, "status": "done", "log_path": "/home/x/saig-job-6.log"}]
    monkeypatch.setattr(cli, "send", lambda cfg, request: pages.pop(0))

    assert cli.cmd_logs(SimpleNamespace(), SimpleNamespace(id=6, follow=False), []) == 0

    captured = capsys.readouterr()
    assert captured.out == "hello\n"
    assert captured.err == "Log file: /home/x/saig-job-6.log\n"


def test_status_with_no_jobs_says_how_to_start(capsys):
    from saig_job.cli import _print_table

    _print_table([])

    assert capsys.readouterr().out == "No jobs yet. Start one with: saig-job run --vram 4 -- <command>\n"


def test_status_table_has_headers(capsys):
    from saig_job.cli import _print_table

    _print_table([{"id": 6, "status": "running", "owner": "alice", "vram": 4, "name": "train"}])

    lines = capsys.readouterr().out.splitlines()
    assert lines[0].split() == ["ID", "STATUS", "OWNER", "VRAM", "NAME"]
    assert lines[1].split() == ["6", "running", "alice", "4", "train"]


def test_missing_config_error_is_one_line_with_next_step(capsys, tmp_path):
    from saig_job.cli import main

    assert main(["--config", str(tmp_path / "nope.yaml"), "status"]) == 1

    err = capsys.readouterr().err
    assert err.count("\n") == 1
    assert err.startswith("saig-job: no config at ")
    assert "run the installer" in err
