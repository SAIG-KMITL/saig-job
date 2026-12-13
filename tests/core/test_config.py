from pathlib import Path

import pytest

from saig_job.core.config import UserLimits, load_config, parse_duration


def write_config(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "config.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def test_empty_file_gets_defaults(tmp_path):
    cfg = load_config(write_config(tmp_path, ""))

    assert cfg.gpu_total_gb == 32.0
    assert cfg.gpu_backend == "nvidia-smi"
    assert cfg.state_dir == Path.home() / ".local/state/saig-job"
    assert cfg.socket_path == cfg.state_dir / "saig-job.sock"
    assert cfg.defaults.timeout_s == 14400
    assert cfg.users == {}
    assert cfg.admins == ()
    assert cfg.mount_allowlist == {}


def test_yaml_values_override_defaults(tmp_path):
    cfg = load_config(write_config(tmp_path, "gpu_backend: fake\ndefaults: {cpus: 4, timeout_s: 30m}\n"))

    assert cfg.gpu_backend == "fake"
    assert cfg.defaults.cpus == 4.0
    assert cfg.defaults.timeout_s == 1800


def test_user_override_inherits_default_limits(tmp_path):
    text = (
        "default_limits: {max_running: 1, max_queued: 5, max_vram_gb: 30, max_timeout_s: 12h}\n"
        "users:\n  alice: {max_running: 3}\n"
    )
    cfg = load_config(write_config(tmp_path, text))

    assert cfg.default_limits == UserLimits(max_running=1, max_queued=5, max_vram_gb=30.0, max_timeout_s=43200)
    assert cfg.users["alice"] == UserLimits(max_running=3, max_queued=5, max_vram_gb=30.0, max_timeout_s=43200)


def test_rejects_unknown_gpu_backend(tmp_path):
    with pytest.raises(ValueError, match="gpu_backend"):
        load_config(write_config(tmp_path, "gpu_backend: tesla\n"))


def test_rejects_unknown_top_level_key(tmp_path):
    with pytest.raises(ValueError, match="gpu_bakend"):
        load_config(write_config(tmp_path, "gpu_bakend: fake\n"))


def test_inference_command_keys_load(tmp_path):
    text = (
        'on_busy_cmd: "docker stop basalt"\n'
        'on_free_cmd: "docker start basalt"\n'
        'inference_health_cmd: "curl -fsS http://127.0.0.1:8081/health"\n'
    )
    cfg = load_config(write_config(tmp_path, text))

    assert cfg.on_busy_cmd == "docker stop basalt"
    assert cfg.on_free_cmd == "docker start basalt"
    assert cfg.inference_health_cmd == "curl -fsS http://127.0.0.1:8081/health"


def test_inference_commands_default_to_empty(tmp_path):
    cfg = load_config(write_config(tmp_path, ""))

    assert (cfg.on_busy_cmd, cfg.on_free_cmd, cfg.inference_health_cmd) == ("", "", "")


@pytest.mark.parametrize("key", ["inference_backend", "inference_container", "inference_health_url"])
def test_rejects_removed_inference_keys(tmp_path, key):
    with pytest.raises(ValueError, match=key):
        load_config(write_config(tmp_path, f"{key}: x\n"))


def test_reserve_must_be_below_total(tmp_path):
    with pytest.raises(ValueError, match="gpu_reserve_gb"):
        load_config(write_config(tmp_path, "gpu_total_gb: 8\ngpu_reserve_gb: 8\n"))


@pytest.mark.parametrize(("text", "seconds"), [("90s", 90), ("30m", 1800), ("4h", 14400), ("120", 120)])
def test_parse_duration(text, seconds):
    assert parse_duration(text) == seconds


@pytest.mark.parametrize("text", ["4d", "0h", "soon"])
def test_parse_duration_rejects_bad_values(text):
    with pytest.raises(ValueError):
        parse_duration(text)


def test_config_path_order(tmp_path, monkeypatch):
    import saig_job.core.config as core_config

    monkeypatch.delenv(core_config.CONFIG_ENV, raising=False)
    monkeypatch.setattr(core_config, "USER_CONFIG", tmp_path / "missing.yaml")
    assert core_config.config_path(None) == core_config.SYSTEM_CONFIG

    user = tmp_path / "user.yaml"
    user.write_text("")
    monkeypatch.setattr(core_config, "USER_CONFIG", user)
    assert core_config.config_path(None) == user

    monkeypatch.setenv(core_config.CONFIG_ENV, str(tmp_path / "env.yaml"))
    assert core_config.config_path(None) == tmp_path / "env.yaml"
    assert core_config.config_path(tmp_path / "arg.yaml") == tmp_path / "arg.yaml"
