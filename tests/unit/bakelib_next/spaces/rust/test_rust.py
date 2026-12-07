import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest
from bake import context
from bake.ui.logger import strip_ansi

from bakelib_next.spaces.rust.space import RustSpace, run_rustup_update

_CARGO_TOML_CONTENT = """\
[package]
name = "test-package"
version = "1.2.3"
"""


@pytest.fixture
def crate(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    cargo_toml = tmp_path / "Cargo.toml"
    cargo_toml.write_text(_CARGO_TOML_CONTENT)
    monkeypatch.chdir(tmp_path)
    return cargo_toml


@pytest.fixture
def rustup_temp_dirs(fake_home: Path) -> list[Path]:
    dirs = [fake_home / ".rustup" / "tmp", fake_home / ".rustup" / "downloads"]
    for directory in dirs:
        directory.mkdir(parents=True)
        (directory / "partial").write_text("stale")
    return dirs


class TestSetVersion:
    def test_dry_run_leaves_cargo_toml_unchanged(
        self, crate: Path, capsys: pytest.CaptureFixture
    ) -> None:
        with context(chdir=crate.parent, dry_run=True):
            RustSpace().version("9.9.9")

        assert crate.read_text() == _CARGO_TOML_CONTENT
        assert "1.2.3 => 9.9.9" in strip_ansi(capsys.readouterr().out)

    def test_writes_cargo_toml(self, crate: Path) -> None:
        with context(chdir=crate.parent, dry_run=False):
            RustSpace().version("9.9.9")

        assert 'version = "9.9.9"' in crate.read_text()


class TestRustupTempCleanup:
    @pytest.mark.parametrize(
        "run",
        [
            pytest.param(lambda space: space.setup_dev(tier=["tools"]), id="setup-dev"),
            pytest.param(lambda space: space.update(), id="update"),
        ],
    )
    def test_dry_run_keeps_temp_dirs(
        self,
        tmp_path: Path,
        rustup_temp_dirs: list[Path],
        run: Callable[[RustSpace], None],
        capsys: pytest.CaptureFixture,
    ) -> None:
        with context(chdir=tmp_path, dry_run=True):
            run(RustSpace())

        assert all((directory / "partial").exists() for directory in rustup_temp_dirs)
        assert "rustup update" in strip_ansi(capsys.readouterr().err)

    def test_removes_temp_dirs(self, rustup_temp_dirs: list[Path]) -> None:
        def run_fn(cmd: str, **_: object) -> subprocess.CompletedProcess[str]:
            return subprocess.CompletedProcess(args=cmd, returncode=0, stdout="", stderr="")

        run_rustup_update(run_fn)

        assert not any(directory.exists() for directory in rustup_temp_dirs)
