from pathlib import Path

import pytest
from bake import context
from bake.ui.logger import strip_ansi

from bakelib_next.spaces.rust.crates import CratesPublisher


@pytest.fixture
def package_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    package = tmp_path / "target" / "package"
    package.mkdir(parents=True)
    (package / "old.crate").write_text("stale")
    monkeypatch.chdir(tmp_path)
    return package


class TestPrePublishSetup:
    def test_dry_run_keeps_target_package(
        self, package_dir: Path, capsys: pytest.CaptureFixture
    ) -> None:
        ctx = context(chdir=package_dir.parents[1], dry_run=True)
        with ctx:
            CratesPublisher._pre_publish_setup(ctx)

        assert (package_dir / "old.crate").exists()
        assert "Would remove target/package" in strip_ansi(capsys.readouterr().out)

    def test_removes_target_package(self, package_dir: Path) -> None:
        ctx = context(chdir=package_dir.parents[1])
        with ctx:
            CratesPublisher._pre_publish_setup(ctx)

        assert not package_dir.exists()
