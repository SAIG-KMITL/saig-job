from pathlib import Path

import pytest

from saig_job.core.config import load_config


def write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "config.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def test_missing_web_block_uses_defaults(tmp_path):
    web = load_config(write(tmp_path, "")).web

    assert (web.bind, web.port, web.session_idle_s, web.session_max_s) == ("0.0.0.0", 8443, 3600, 43200)
    assert (web.login_max_fails, web.login_window_s, web.pam_service) == (5, 300, "login")
    assert web.tls_cert == Path("/etc/saig-job/tls/cert.pem")
    assert (web.min_uid, web.deny_users) == (1000, ())


def test_login_policy_keys_are_read(tmp_path):
    web = load_config(write(tmp_path, "web: {min_uid: 500, deny_users: [bob]}\n")).web

    assert (web.min_uid, web.deny_users) == (500, ("bob",))


def test_min_uid_below_one_is_rejected(tmp_path):
    with pytest.raises(ValueError):
        load_config(write(tmp_path, "web: {min_uid: 0}\n"))


def test_web_block_overrides_single_keys(tmp_path):
    web = load_config(write(tmp_path, "web: {port: 9443, login_max_fails: 3}\n")).web

    assert web.port == 9443
    assert web.login_max_fails == 3
    assert web.bind == "0.0.0.0"


@pytest.mark.parametrize("text", ["web: {port: 70000}\n", "web: {session_idle_s: 0}\n", "web: {nope: 1}\n"])
def test_bad_web_values_are_rejected(tmp_path, text):
    with pytest.raises(ValueError):
        load_config(write(tmp_path, text))


def test_template_config_loads():
    web = load_config(Path(__file__).resolve().parents[2] / "config.yaml").web

    assert web.port == 8443
