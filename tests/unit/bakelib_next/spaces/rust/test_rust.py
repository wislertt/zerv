import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest
from bake import context
from bake.ui.logger import strip_ansi
from bakelib.spaces.rust.space import RustSpace as _BakelibRustSpace

from bakelib_next.spaces.rust.space import RustSpace, run_rustup_update
from tests.unit.bakelib_next.conftest import Run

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


_WORKSPACE_CARGO_TOML = """\
[workspace]
resolver = "3"
members = ["rust"]

[workspace.package]
version = "2.0.0"
edition = "2024"
"""

_MEMBER_CARGO_TOML = """\
[package]
name = "member"
version = "1.2.3"
edition.workspace = true
"""

_INHERITING_MEMBER_CARGO_TOML = """\
[package]
name = "member"
version.workspace = true
edition.workspace = true
"""

_RUST_LINT_STEPS = ["cargo-sort", "cargo-fmt", "clippy"]


class _MemberSpace(RustSpace):
    rust_project_dir = "rust"


@pytest.fixture
def workspace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    (tmp_path / "Cargo.toml").write_text(_WORKSPACE_CARGO_TOML)
    (tmp_path / "Cargo.lock").write_text("version = 4\n")
    (tmp_path / "rust").mkdir()
    (tmp_path / "rust" / "Cargo.toml").write_text(_MEMBER_CARGO_TOML)
    monkeypatch.chdir(tmp_path)
    return tmp_path


def _cargo_runs(runs: list[Run]) -> list[Run]:
    return [run for run in runs if run.cmd.startswith("cargo")]


class TestVirtualWorkspaceMember:
    def test_reads_member_version_and_name(self, workspace: Path) -> None:
        with context(chdir=workspace):
            space = _MemberSpace()

            assert (space._version, space._package_name) == ("1.2.3", "member")

    def test_reads_inherited_workspace_version(self, workspace: Path) -> None:
        (workspace / "rust" / "Cargo.toml").write_text(_INHERITING_MEMBER_CARGO_TOML)

        with context(chdir=workspace):
            assert _MemberSpace()._version == "2.0.0"

    def test_sets_member_version(self, workspace: Path) -> None:
        with context(chdir=workspace):
            _MemberSpace().version("9.9.9")

        assert 'version = "9.9.9"' in (workspace / "rust" / "Cargo.toml").read_text()
        assert (workspace / "Cargo.toml").read_text() == _WORKSPACE_CARGO_TOML

    def test_sets_inherited_version_in_workspace_root(self, workspace: Path) -> None:
        (workspace / "rust" / "Cargo.toml").write_text(_INHERITING_MEMBER_CARGO_TOML)

        with context(chdir=workspace):
            _MemberSpace().version("9.9.9")

        assert (workspace / "rust" / "Cargo.toml").read_text() == _INHERITING_MEMBER_CARGO_TOML
        assert (workspace / "Cargo.toml").read_text() == _WORKSPACE_CARGO_TOML.replace(
            'version = "2.0.0"', 'version = "9.9.9"'
        )

    def test_dry_run_leaves_manifests_unchanged(self, workspace: Path) -> None:
        with context(chdir=workspace, dry_run=True):
            _MemberSpace().version("9.9.9")

        assert (workspace / "rust" / "Cargo.toml").read_text() == _MEMBER_CARGO_TOML
        assert (workspace / "Cargo.toml").read_text() == _WORKSPACE_CARGO_TOML

    def test_lint_runs_cargo_in_member(self, workspace: Path, runs: list[Run]) -> None:
        with context(chdir=workspace, dry_run=True):
            _MemberSpace().lint(slow=1, include=_RUST_LINT_STEPS)

        cargo = _cargo_runs(runs)
        assert len(cargo) == 3
        assert {run.cwd for run in cargo} == {"rust"}

    def test_update_runs_cargo_update_in_member(self, workspace: Path, runs: list[Run]) -> None:
        with context(chdir=workspace, dry_run=True):
            _MemberSpace().update(include=["cargo-update"])

        assert _cargo_runs(runs) == [Run("cargo update", "rust")]

    def test_ci_caches_target_and_hashes_lockfile_at_workspace_root(self, workspace: Path) -> None:
        with context(chdir=workspace):
            space = _MemberSpace()

            assert "target" in space._get_ci_cache_paths()
            assert "Cargo.lock" in space._get_ci_cache_key_files()

    def test_ci_follows_a_member_with_its_own_lockfile(self, workspace: Path) -> None:
        (workspace / "Cargo.lock").unlink()
        (workspace / "rust" / "Cargo.lock").write_text("version = 4\n")

        with context(chdir=workspace):
            space = _MemberSpace()
            paths, key_files = space._get_ci_cache_paths(), space._get_ci_cache_key_files()

        assert "rust/target" in paths
        assert "target" not in paths
        assert "rust/Cargo.lock" in key_files
        assert "Cargo.lock" not in key_files


class TestNoProjectDir:
    def test_behaves_like_bakelib(self, crate: Path, runs: list[Run]) -> None:
        def observe(space: _BakelibRustSpace) -> tuple[object, ...]:
            runs.clear()
            space.lint(slow=1, include=_RUST_LINT_STEPS)
            space.update(include=["cargo-update"])
            return (
                _cargo_runs(runs),
                space._version,
                space._package_name,
                space._get_ci_cache_paths(),
                space._get_ci_cache_key_files(),
            )

        with context(chdir=crate.parent, dry_run=True):
            assert observe(RustSpace()) == observe(_BakelibRustSpace())
