from __future__ import annotations

import pytest
from zerv import ZervError, render

DEBUG_LOG = "Zerv started with args"


@pytest.fixture(autouse=True)
def default_logging(monkeypatch):
    monkeypatch.delenv("RUST_LOG", raising=False)
    monkeypatch.delenv("ZERV_FORCE_RUST_LOG_OFF", raising=False)


def test_verbose_forwards_logs_to_stderr(capsys):
    assert render("1.2.3", verbose=True) == "1.2.3"
    captured = capsys.readouterr()
    assert DEBUG_LOG in captured.err
    assert captured.out == ""


def test_without_verbose_nothing_on_stderr(capsys):
    assert render("1.2.3") == "1.2.3"
    assert capsys.readouterr().err == ""


def test_verbose_failure_forwards_logs_without_error_line(capsys):
    with pytest.raises(ZervError) as exc_info:
        render("not-a-version", verbose=True)
    assert exc_info.value.kind == "InvalidVersion"
    err = capsys.readouterr().err
    assert DEBUG_LOG in err
    assert '"kind"' not in err
    assert exc_info.value.message not in err
