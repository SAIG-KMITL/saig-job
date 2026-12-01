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
