import json
from pathlib import Path

import pytest
import typer
from bake import context
from bakelib.spaces.node import BunSpace as _BakelibBunSpace

from bakelib_next.spaces.node import BunSpace
from bakelib_next.spaces.rust import RustSpace
from tests.unit.bakelib_next.conftest import Run

_PACKAGE_JSON = {"name": "pkg", "version": "1.2.3", "scripts": {"test": "node --test"}}


class _SubfolderBunSpace(BunSpace):
    node_project_dir = "nodejs"


@pytest.fixture
def bun_package(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    package = tmp_path / "nodejs"
    package.mkdir()
    (package / "package.json").write_text(json.dumps(_PACKAGE_JSON, indent=4) + "\n")
    (package / "bun.lock").write_text("{}\n")
    monkeypatch.chdir(tmp_path)
    return package


def _bun_installs(commands: list[str]) -> list[str]:
    return [command for command in commands if command.startswith("bun install")]


class TestCiInstall:
    def test_installs_the_subfolder_without_lifecycle_scripts(self, bun_package: Path) -> None:
        with context(chdir=bun_package.parent):
            installs = _bun_installs(_SubfolderBunSpace()._get_ci_install_commands())

        assert installs == ["bun install --frozen-lockfile --cwd nodejs --ignore-scripts"]

    @pytest.mark.parametrize(
        ("install", "ci_install"),
        [
            (
                "bun install --frozen-lockfile --cwd nodejs",
                "bun install --frozen-lockfile --cwd nodejs --ignore-scripts",
            ),
            (
                "bun i --cwd nodejs --frozen-lockfile",
                "bun i --cwd nodejs --frozen-lockfile --ignore-scripts",
            ),
            (
                "cd nodejs && bun install --frozen-lockfile && bun run build",
                "cd nodejs && bun install --frozen-lockfile --ignore-scripts && bun run build",
            ),
        ],
    )
    def test_keeps_ignore_scripts_when_a_subclass_overrides_the_install_commands(
        self, bun_package: Path, install: str, ci_install: str
    ) -> None:
        class _CustomInstall(BunSpace):
            def _get_install_commands(self) -> list[str]:
                return [install]

        with context(chdir=bun_package.parent):
            ci = _CustomInstall()._get_ci_install_commands()

        assert ci == [ci_install]

    def test_does_not_repeat_ignore_scripts(self, bun_package: Path) -> None:
        class _AlreadySkipping(BunSpace):
            def _get_install_commands(self) -> list[str]:
                return ["bun install --ignore-scripts --frozen-lockfile"]

        with context(chdir=bun_package.parent):
            ci = _AlreadySkipping()._get_ci_install_commands()

        assert ci == ["bun install --ignore-scripts --frozen-lockfile"]

    def test_keeps_ignore_scripts_when_a_subclass_changes_the_install_args(
        self, bun_package: Path
    ) -> None:
        class _ProductionInstall(_SubfolderBunSpace):
            def _bun_install_args(self) -> list[str]:
                return [*super()._bun_install_args(), "--production"]

        with context(chdir=bun_package.parent):
            space = _ProductionInstall()
            local = _bun_installs(space._get_install_commands())
            ci = _bun_installs(space._get_ci_install_commands())

        assert local == ["bun install --frozen-lockfile --cwd nodejs --production"]
        assert ci == ["bun install --frozen-lockfile --cwd nodejs --production --ignore-scripts"]


class TestPackageJsonVersion:
    def test_reads_the_subfolder_package_version(self, bun_package: Path) -> None:
        with context(chdir=bun_package.parent):
            assert _SubfolderBunSpace()._version == "1.2.3"

    def test_sets_the_version_keeping_formatting(self, bun_package: Path) -> None:
        original = (bun_package / "package.json").read_text()

        with context(chdir=bun_package.parent, dry_run=False):
            _SubfolderBunSpace().version("2.0.0-rc.1")

        assert (bun_package / "package.json").read_text() == original.replace(
            '"version": "1.2.3"', '"version": "2.0.0-rc.1"'
        )

    def test_dry_run_leaves_package_json_unchanged(self, bun_package: Path) -> None:
        original = (bun_package / "package.json").read_text()

        with context(chdir=bun_package.parent, dry_run=True):
            _SubfolderBunSpace().version("2.0.0")

        assert (bun_package / "package.json").read_text() == original

    def test_a_crate_at_another_version_is_a_mismatch(self, bun_package: Path) -> None:
        (bun_package.parent / "rust").mkdir()
        (bun_package.parent / "rust" / "Cargo.toml").write_text(
            '[package]\nname = "pkg"\nversion = "1.2.4"\n'
        )

        class _Both(RustSpace, _SubfolderBunSpace):
            rust_project_dir = "rust"

            def _get_version(self) -> str:
                return self._get_consistent_version((RustSpace, _SubfolderBunSpace))

        with context(chdir=bun_package.parent), pytest.raises(ValueError, match="mismatch"):
            _ = _Both()._version


class TestSubfolderPackage:
    def test_scripts_run_in_the_package_folder(self, bun_package: Path, runs: list[Run]) -> None:
        with context(chdir=bun_package.parent, dry_run=True):
            _SubfolderBunSpace().test()

        assert runs == [Run("bun run test", "nodejs")]

    def test_update_runs_in_the_package_folder(self, bun_package: Path, runs: list[Run]) -> None:
        with context(chdir=bun_package.parent, dry_run=True):
            _SubfolderBunSpace().update(include=["bun-update"])

        assert runs == [Run("bun update", "nodejs")]

    @pytest.mark.parametrize("where", ["nodejs", "."])
    def test_lint_fails_on_an_npm_lockfile(self, bun_package: Path, where: str) -> None:
        (bun_package.parent / where / "package-lock.json").write_text("{}\n")

        with context(chdir=bun_package.parent), pytest.raises(typer.Exit):
            _SubfolderBunSpace()._fail_on_stray_lockfiles()

    def test_lint_passes_with_its_own_lockfile(self, bun_package: Path) -> None:
        with context(chdir=bun_package.parent):
            _SubfolderBunSpace()._fail_on_stray_lockfiles()

    def test_ci_caches_and_hashes_the_package_folder(self, bun_package: Path) -> None:
        with context(chdir=bun_package.parent):
            space = _SubfolderBunSpace()
            paths, key_files = space._get_ci_cache_paths(), space._get_ci_cache_key_files()

        assert {"~/.bun/install/cache", "nodejs/node_modules"} <= paths
        assert "node_modules" not in paths
        assert {"nodejs/bun.lock", "nodejs/package.json"} <= key_files
        assert not {"bun.lock", "package.json"} & key_files


class TestNoProjectDir:
    def test_behaves_like_bakelib(
        self, bun_package: Path, runs: list[Run], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(bun_package)

        def observe(space: _BakelibBunSpace) -> tuple[object, ...]:
            runs.clear()
            space.test()
            space.update(include=["bun-update"])
            return (
                list(runs),
                space._scripts(),
                space._get_install_commands(),
                space._get_ci_install_commands(),
                space._get_ci_cache_paths(),
                space._get_ci_cache_key_files(),
            )

        with context(chdir=bun_package, dry_run=True):
            assert observe(BunSpace()) == observe(_BakelibBunSpace())
