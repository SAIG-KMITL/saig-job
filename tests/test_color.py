import io

import pytest

from saig_job.core.color import paint, status_style


class FakeStream(io.StringIO):
    def __init__(self, tty: bool):
        super().__init__()
        self._tty = tty

    def isatty(self) -> bool:
        return self._tty


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.delenv("FORCE_COLOR", raising=False)


def test_enabled_only_on_tty(monkeypatch):
    from saig_job.core.color import enabled

    assert enabled(FakeStream(tty=True)) is True
    assert enabled(FakeStream(tty=False)) is False


def test_no_color_disables_on_tty(monkeypatch):
    from saig_job.core.color import enabled

    monkeypatch.setenv("NO_COLOR", "1")

    assert enabled(FakeStream(tty=True)) is False


def test_force_color_enables_without_tty(monkeypatch):
    from saig_job.core.color import enabled

    monkeypatch.setenv("FORCE_COLOR", "1")

    assert enabled(FakeStream(tty=False)) is True


def test_no_color_wins_over_force_color(monkeypatch):
    from saig_job.core.color import enabled

    monkeypatch.setenv("NO_COLOR", "1")
    monkeypatch.setenv("FORCE_COLOR", "1")

    assert enabled(FakeStream(tty=False)) is False


def test_paint_is_plain_when_disabled():
    assert paint("hello", "bold red", FakeStream(tty=False)) == "hello"


def test_paint_wraps_text_when_enabled():
    assert paint("hi", "bold green", FakeStream(tty=True)) == "\033[1;32mhi\033[0m"


def test_paint_without_style_is_plain_even_on_tty():
    assert paint("hi", "", FakeStream(tty=True)) == "hi"


@pytest.mark.parametrize(
    ("status", "style"),
    [
        ("queued", "yellow"),
        ("running", "cyan"),
        ("done", "green"),
        ("failed", "red"),
        ("killed", "red"),
        ("timeout", "red"),
        ("cancelled", "magenta"),
        ("weird", ""),
    ],
)
def test_status_style(status, style):
    assert status_style(status) == style
