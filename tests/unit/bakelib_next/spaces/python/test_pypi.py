from pathlib import Path

import pytest
from bake import context
from bake.ui.logger import strip_ansi

from bakelib_next.spaces.python.pypi import PyPIPublisher


@pytest.fixture
def dist(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    (tmp_path / "dist").mkdir()
    (tmp_path / "dist" / "old.whl").write_text("stale")
    monkeypatch.chdir(tmp_path)
    return tmp_path / "dist"


class TestPrePublishSetup:
    def test_dry_run_keeps_dist(self, dist: Path, capsys: pytest.CaptureFixture) -> None:
        ctx = context(chdir=dist.parent, dry_run=True)
        with ctx:
            PyPIPublisher._pre_publish_setup(ctx)

        assert (dist / "old.whl").exists()
        assert "Would remove dist" in strip_ansi(capsys.readouterr().out)

    def test_removes_dist(self, dist: Path) -> None:
        ctx = context(chdir=dist.parent)
        with ctx:
            PyPIPublisher._pre_publish_setup(ctx)

        assert not dist.exists()
