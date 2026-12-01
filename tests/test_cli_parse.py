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


SUBMIT_REPLY = {
    "ok": True,
    "id": 6,
    "name": "my-train",
    "vram": 4,
    "cpus": 1,
    "mem_gb": 8,
    "timeout_s": 14400,
    "workdir": "/home/saigtest/gputest",
    "home": "/home/saigtest",
    "log_path": "/home/saigtest/saig-job-6.log",
    "mounts": [
        "/srv/datasets:/data:ro",
        "/home/saigtest/jobs/saigtest/out:/out:rw",
    ],
}

SUBMIT_OUTPUT = (
    "Submitted job 6\n"
    "Job:            my-train (job 6)\n"
    "Uses:           4 GB GPU memory, 1 CPU, 8 GB RAM\n"
    "Time limit:     4 hours (job stops after this)\n"
    "Folder in job:  /home/saigtest/gputest  ->  /work  (read and write)\n"
    "Home in job:    /home/saigtest  ->  /home/saigtest  (read and write, saved between jobs)\n"
    "Extra folder:   /srv/datasets -> /data (read only)\n"
    "Extra folder:   /home/saigtest/jobs/saigtest/out -> /out (read and write)\n"
    "Log file:       /home/saigtest/saig-job-6.log\n"
    "Follow it:      saig-job logs 6 -f\n"
)


def test_submit_prints_job_summary_home_folder_and_follow_line(capsys, monkeypatch):
    from types import SimpleNamespace

    from saig_job import cli

    monkeypatch.setattr(cli, "send", lambda cfg, request: SUBMIT_REPLY)

    assert cli._submit(SimpleNamespace(), {"command": "echo hi", "vram": 4}) == 0

    assert capsys.readouterr().out == SUBMIT_OUTPUT


def test_submit_without_mounts_has_no_extra_folder_line():
    from saig_job.cli import _submit_lines

    lines = _submit_lines({**SUBMIT_REPLY, "mounts": []})

    assert not any(line.startswith("Extra folder") for line in lines)


@pytest.mark.parametrize(
    ("seconds", "text"),
    [
        (14400, "4 hours"),
        (5400, "1 hour 30 minutes"),
        (3600, "1 hour"),
        (1800, "30 minutes"),
        (90, "1 minute 30 seconds"),
        (0, "0 seconds"),
    ],
)
def test_format_duration(seconds, text):
    from saig_job.cli import format_duration

    assert format_duration(seconds) == text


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
    assert lines[0].split() == ["ID", "STATUS", "OWNER", "VRAM", "(GB)", "NAME"]
    assert lines[1].split() == ["6", "running", "alice", "4", "train"]


def test_missing_config_error_is_one_line_with_next_step(capsys, tmp_path):
    from saig_job.cli import main

    assert main(["--config", str(tmp_path / "nope.yaml"), "status"]) == 1

    err = capsys.readouterr().err
    assert err.count("\n") == 1
    assert err.startswith("saig-job: no config at ")
    assert "run the installer" in err


def test_check_prints_plain_summary(capsys, monkeypatch, tmp_path):
    from types import SimpleNamespace

    from saig_job import cli

    job_file = tmp_path / "job.yaml"
    job_file.write_text("command: echo hi\nvram: 4\n")
    spec = {
        "name": "my-train",
        "vram": 4.0,
        "cpus": 1.0,
        "mem_gb": 8.0,
        "timeout_s": 14400,
        "workdir": "/home/saigtest/gputest",
        "mounts": ["datasets:/data:ro"],
    }
    monkeypatch.setattr(cli, "normalize_spec", lambda *args: spec)
    monkeypatch.setattr(cli, "resolve_mounts", lambda user, mounts, cfg: ["/srv/datasets:/data:ro"])
    monkeypatch.setattr(cli, "user_home", lambda user: "/home/saigtest")
    monkeypatch.setattr(cli, "_current_user", lambda: "saigtest")

    assert cli.cmd_check(None, SimpleNamespace(file=str(job_file)), []) == 0

    assert capsys.readouterr().out == (
        "Job file is OK. It would run like this:\n"
        "Job:            my-train\n"
        "Uses:           4 GB GPU memory, 1 CPU, 8 GB RAM\n"
        "Time limit:     4 hours\n"
        "Folder in job:  /home/saigtest/gputest  ->  /work  (read and write)\n"
        "Home in job:    /home/saigtest  ->  /home/saigtest  (read and write, saved between jobs)\n"
        "Extra folder:   /srv/datasets -> /data (read only)\n"
    )


def test_ctrl_c_exits_quietly_with_130(capsys, monkeypatch):
    from saig_job import cli

    def interrupted(cfg, args, tail):
        raise KeyboardInterrupt

    monkeypatch.setattr(cli, "_load_config", lambda path: None)
    monkeypatch.setitem(cli.COMMANDS, "status", interrupted)

    assert cli.main(["status"]) == 130
    assert "Traceback" not in capsys.readouterr().err
