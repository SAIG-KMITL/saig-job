import argparse

import pytest

from saig_job.cli import client, commands
from saig_job.cli import main as cli_main
from saig_job.cli.client import CliError
from saig_job.cli.parser import build_run_spec, parse_args


def patch_send(monkeypatch, fake):
    monkeypatch.setattr(client, "send", fake)
    monkeypatch.setattr(commands, "send", fake)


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
            "--vram",
            "12",
            "--name",
            "x",
            "--timeout",
            "4h",
            "--mount",
            "datasets:/data:ro",
            "--env",
            "WANDB_MODE=offline",
            "--",
            "python",
            "train.py",
            "--epochs",
            "20",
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
    from saig_job.cli.commands import GUIDE
    from saig_job.cli.main import main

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
)


def test_submit_prints_job_summary_home_folder_and_follow_line(capsys, monkeypatch):
    from types import SimpleNamespace

    patch_send(monkeypatch, lambda cfg, request: SUBMIT_REPLY)

    assert commands._submit(SimpleNamespace(), {"command": "echo hi", "vram": 4}, follow=False) == 0

    assert capsys.readouterr().out == SUBMIT_OUTPUT


def test_submit_output_has_no_log_lines():
    from saig_job.cli.format import submit_lines

    assert not any("Log file" in line or "Follow it" in line for line in submit_lines(SUBMIT_REPLY))


def test_queue_command_parses_without_args():
    args, _ = parse_args(["queue"])

    assert args.command == "queue"


def test_queue_table_shows_owner_and_empty_text(capsys):
    from saig_job.cli.format import NO_QUEUE_TEXT, print_table

    print_table([], show_owner=True, empty_text=NO_QUEUE_TEXT)

    assert capsys.readouterr().out == "Nothing is queued or running.\n"


def test_submit_without_mounts_has_no_extra_folder_line():
    from saig_job.cli.format import submit_lines

    lines = submit_lines({**SUBMIT_REPLY, "mounts": []})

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
    from saig_job.core.config import format_duration

    assert format_duration(seconds) == text


def test_logs_prints_log_file_header_to_stderr_and_data_to_stdout(capsys, monkeypatch):
    from types import SimpleNamespace

    pages = [{"ok": True, "data": "hello\n", "offset": 6, "status": "done", "log_path": "/home/x/saig-job-6.log"}]
    patch_send(monkeypatch, lambda cfg, request: pages.pop(0))

    assert commands.cmd_logs(SimpleNamespace(), SimpleNamespace(id=6, follow=False), []) == 0

    captured = capsys.readouterr()
    assert captured.out == "hello\n"
    assert captured.err == "Log file: /home/x/saig-job-6.log\n"


def test_status_with_no_jobs_says_how_to_start(capsys):
    from saig_job.cli.format import print_table

    print_table([])

    assert capsys.readouterr().out == "No jobs yet. Start one with: saig-job run --vram 4 -- <command>\n"


def test_status_table_has_time_and_exit_and_no_owner(capsys):
    from saig_job.cli.format import print_table

    rows = [
        {"id": 6, "status": "running", "owner": "alice", "vram": 4, "name": "train", "started_at": 1000.0},
        {
            "id": 5,
            "status": "done",
            "owner": "bob",
            "vram": 2,
            "name": "eval",
            "started_at": 0.0,
            "finished_at": 90.0,
            "exit_code": 0,
        },
    ]
    print_table(rows, now=1060.0)

    lines = capsys.readouterr().out.splitlines()
    assert lines[0].split() == ["ID", "STATUS", "NAME", "VRAM", "(GB)", "TIME", "EXIT"]
    assert lines[1].split() == ["6", "running", "train", "4", "1", "minute", "-"]
    assert lines[2].split() == ["5", "done", "eval", "2", "1", "minute", "30", "seconds", "0"]


def test_status_table_shows_owner_with_all(capsys):
    from saig_job.cli.format import print_table

    print_table([{"id": 6, "status": "queued", "owner": "alice", "vram": 4, "name": "train"}], show_owner=True, now=0.0)

    lines = capsys.readouterr().out.splitlines()
    assert lines[0].split() == ["ID", "STATUS", "OWNER", "NAME", "VRAM", "(GB)", "TIME", "EXIT"]
    assert lines[1].split() == ["6", "queued", "alice", "train", "4", "-", "-"]


def test_submit_and_run_take_follow_flag():
    assert parse_args(["submit", "-f"])[0].follow is True
    assert parse_args(["submit"])[0].follow is False
    assert parse_args(["run", "--vram", "4", "-f", "--", "echo", "hi"])[0].follow is True


def test_logs_id_is_optional():
    args, _ = parse_args(["logs"])
    assert args.id is None
    assert parse_args(["logs", "12", "-f"])[0].id == 12


def test_logs_without_id_and_no_jobs_says_how_to_start(monkeypatch):
    from types import SimpleNamespace

    patch_send(monkeypatch, lambda cfg, request: {"ok": True, "jobs": []})

    with pytest.raises(CliError, match=r"No jobs yet. Start one with: saig-job run --vram 4 -- <command>"):
        commands.cmd_logs(SimpleNamespace(), SimpleNamespace(id=None, follow=False), [])


def test_logs_without_id_uses_newest_job(capsys, monkeypatch):
    from types import SimpleNamespace

    def fake_send(cfg, request):
        if request["op"] == "status":
            return {"ok": True, "jobs": [{"id": 3}, {"id": 9}, {"id": 7}]}
        return {"ok": True, "data": "last\n", "offset": 5, "status": "done", "log_path": "/home/x/saig-job-9.log"}

    patch_send(monkeypatch, fake_send)

    assert commands.cmd_logs(SimpleNamespace(), SimpleNamespace(id=None, follow=False), []) == 0
    assert capsys.readouterr().out == "last\n"


def test_follow_prints_final_line_and_returns_job_exit_code(capsys, monkeypatch):
    from types import SimpleNamespace

    pages = [
        {"ok": True, "data": "boom\n", "offset": 5, "status": "failed", "log_path": "/home/x/saig-job-6.log"},
        {"ok": True, "data": "", "offset": 5, "status": "failed", "log_path": "/home/x/saig-job-6.log"},
    ]

    def fake_send(cfg, request):
        if request["op"] == "status":
            return {
                "ok": True,
                "jobs": [{"id": 6, "status": "failed", "exit_code": 3, "started_at": 100.0, "finished_at": 3700.0}],
            }
        return pages.pop(0)

    patch_send(monkeypatch, fake_send)

    assert commands._follow_and_report(SimpleNamespace(), 6) == 3

    captured = capsys.readouterr()
    assert captured.out == "boom\n"
    assert captured.err.splitlines()[-1] == "Job 6 failed, exit 3, took 1 hour"


def test_follow_final_line_uses_dashes_when_fields_missing(capsys, monkeypatch):
    from types import SimpleNamespace

    def fake_send(cfg, request):
        if request["op"] == "status":
            return {"ok": True, "jobs": [{"id": 6, "status": "killed"}]}
        return {"ok": True, "data": "", "offset": 0, "status": "killed", "log_path": "/x"}

    patch_send(monkeypatch, fake_send)

    assert commands._follow_and_report(SimpleNamespace(), 6) == 1
    assert capsys.readouterr().err.splitlines()[-1] == "Job 6 killed, exit -, took -"


def test_ctrl_c_while_following_returns_130_and_says_job_keeps_running(capsys, monkeypatch):
    from types import SimpleNamespace

    def fake_send(cfg, request):
        raise KeyboardInterrupt

    patch_send(monkeypatch, fake_send)

    assert commands._follow_and_report(SimpleNamespace(), 6) == 130
    assert capsys.readouterr().err.splitlines()[-1] == (
        "Stopped following. Job 6 keeps running. Cancel it with: saig-job cancel 6"
    )


def test_gpu_prints_summary_and_bar(capsys, monkeypatch):
    from types import SimpleNamespace

    reply = {
        "ok": True,
        "card_gb": 32,
        "reserve_gb": 1,
        "jobs_gb": 15,
        "free_gb": 16,
        "running": 2,
        "queued": 3,
        "my_running": 1,
        "my_queued": 1,
    }
    patch_send(monkeypatch, lambda cfg, request: reply)

    assert commands.cmd_gpu(SimpleNamespace(), SimpleNamespace(), []) == 0

    assert capsys.readouterr().out == (
        "GPU:            32 GB card, 1 GB kept back\n"
        "Jobs use:       15 GB (2 running)\n"
        "Free for jobs:  16 GB\n"
        "Waiting:        3 jobs (1 yours)\n"
        "                [###############...............] 15/31 GB\n"
    )


def test_missing_config_error_is_one_line_with_next_step(capsys, tmp_path):
    from saig_job.cli.main import main

    assert main(["--config", str(tmp_path / "nope.yaml"), "status"]) == 1

    err = capsys.readouterr().err
    assert err.count("\n") == 1
    assert err.startswith("saig-job: no config at ")
    assert "run the installer" in err


def test_check_prints_plain_summary(capsys, monkeypatch, tmp_path):
    from types import SimpleNamespace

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
    monkeypatch.setattr(commands, "normalize_spec", lambda *args: spec)
    monkeypatch.setattr(commands, "resolve_mounts", lambda user, mounts, cfg: ["/srv/datasets:/data:ro"])
    monkeypatch.setattr(commands, "user_home", lambda user: "/home/saigtest")
    monkeypatch.setattr(commands, "current_user", lambda: "saigtest")

    assert commands.cmd_check(None, SimpleNamespace(file=str(job_file)), []) == 0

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
    def interrupted(cfg, args, tail):
        raise KeyboardInterrupt

    monkeypatch.setattr(cli_main, "_load_config", lambda path: None)
    monkeypatch.setitem(commands.COMMANDS, "status", interrupted)

    assert cli_main.main(["status"]) == 130
    assert "Traceback" not in capsys.readouterr().err
