from pathlib import Path

import pytest
import typer
from bake import context
from bake.ui.logger import strip_ansi

from bakelib_next.spaces.python.space import PythonSpace
from tests.unit.bakelib_next.conftest import Run

_WORKSPACE_PYPROJECT = """\
[project]
name = "root"
version = "0.0.0"
requires-python = ">=3.11"

[tool.uv]
package = false

[tool.uv.workspace]
members = ["python"]
"""

_MEMBER_PYPROJECT = """\
[project]
name = "member"
version = "1.2.3"
requires-python = ">=3.11"
"""

_PYTHON_LINT_STEPS = ["toml-sort-pyproject", "ruff-format", "ruff-check", "ty", "deptry"]


class _MemberSpace(PythonSpace):
    python_project_dir = "python"


@pytest.fixture
def workspace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    (tmp_path / "pyproject.toml").write_text(_WORKSPACE_PYPROJECT)
    (tmp_path / "python").mkdir()
    (tmp_path / "python" / "pyproject.toml").write_text(_MEMBER_PYPROJECT)
    monkeypatch.chdir(tmp_path)
    return tmp_path


def _uv_runs(runs: list[Run]) -> list[Run]:
    return [run for run in runs if run.cmd.startswith("uv ")]


def _pytest_runs(runs: list[Run]) -> list[Run]:
    return [run for run in runs if run.cmd.startswith("uv run pytest")]


class TestUvWorkspaceMember:
    def test_lint_runs_python_tools_in_member(self, workspace: Path, runs: list[Run]) -> None:
        with context(chdir=workspace, dry_run=True):
            _MemberSpace().lint(slow=1, include=_PYTHON_LINT_STEPS)

        tools = _uv_runs(runs)
        assert len(tools) == len(_PYTHON_LINT_STEPS)
        assert {run.cwd for run in tools} == {"python"}

    def test_test_runs_member_unit_tests_in_member(self, workspace: Path, runs: list[Run]) -> None:
        (workspace / "python" / "tests" / "unit").mkdir(parents=True)

        with context(chdir=workspace, dry_run=True):
            _MemberSpace().test()

        [pytest_run] = _pytest_runs(runs)
        assert pytest_run.cmd.startswith("uv run pytest tests/unit/ --cov=src ")
        assert pytest_run.cwd == "python"

    def test_test_falls_back_to_member_tests_folder(self, workspace: Path, runs: list[Run]) -> None:
        (workspace / "tests" / "unit").mkdir(parents=True)
        (workspace / "python" / "tests").mkdir()

        with context(chdir=workspace, dry_run=True):
            _MemberSpace().test()

        [pytest_run] = _pytest_runs(runs)
        assert pytest_run.cmd.startswith("uv run pytest tests/ ")
        assert pytest_run.cwd == "python"

    def test_test_all_and_integration_find_member_tests(
        self, workspace: Path, runs: list[Run]
    ) -> None:
        (workspace / "python" / "tests" / "unit").mkdir(parents=True)
        (workspace / "python" / "tests" / "integration").mkdir()

        with context(chdir=workspace, dry_run=True):
            space = _MemberSpace()
            space.test_all()
            space.test_integration()

        assert [(run.cmd.split()[3], run.cwd) for run in _pytest_runs(runs)] == [
            ("tests/", "python"),
            ("tests/integration/", "python"),
        ]

    def test_test_all_ignores_root_unit_tests(self, workspace: Path, runs: list[Run]) -> None:
        (workspace / "tests" / "unit").mkdir(parents=True)

        with context(chdir=workspace, dry_run=True), pytest.raises(typer.Exit):
            _MemberSpace().test_all()

        assert _pytest_runs(runs) == []

    def test_reads_member_version_and_name(self, workspace: Path) -> None:
        with context(chdir=workspace):
            space = _MemberSpace()

            assert (space._version, space._package_name) == ("1.2.3", "member")

    def test_sets_member_version(self, workspace: Path) -> None:
        with context(chdir=workspace):
            _MemberSpace().version("9.9.9")

        assert 'version = "9.9.9"' in (workspace / "python" / "pyproject.toml").read_text()
        assert (workspace / "pyproject.toml").read_text() == _WORKSPACE_PYPROJECT

    def test_set_version_keeps_the_shared_venv(self, workspace: Path, runs: list[Run]) -> None:
        with context(chdir=workspace, dry_run=True):
            _MemberSpace().version("9.9.9")

        assert Run("uv version 9.9.9 --no-sync", "python") in runs

    def test_dry_run_leaves_member_pyproject_unchanged(
        self, workspace: Path, capsys: pytest.CaptureFixture
    ) -> None:
        with context(chdir=workspace, dry_run=True):
            _MemberSpace().version("9.9.9")

        assert (workspace / "python" / "pyproject.toml").read_text() == _MEMBER_PYPROJECT
        assert "uv version 9.9.9" in strip_ansi(capsys.readouterr().err)

    def test_install_syncs_every_workspace_member(self, workspace: Path) -> None:
        with context(chdir=workspace):
            commands = _MemberSpace()._get_install_commands()

        assert "uv sync --all-extras --all-groups --frozen --all-packages" in commands

    def test_ci_caches_root_venv_and_hashes_root_lockfile(self, workspace: Path) -> None:
        with context(chdir=workspace):
            space = _MemberSpace()
            paths, key_files = space._get_ci_cache_paths(), space._get_ci_cache_key_files()

        assert "${{ github.workspace }}/.venv" in paths
        assert "uv.lock" in key_files

    def test_requires_python_from_the_workspace_venv(self, workspace: Path) -> None:
        with context(chdir=workspace):
            python_paths = _MemberSpace()._get_required_cli_tools()["python"] or set()

        assert {path.parent for path in python_paths} == {workspace / ".venv"}

    def test_update_locks_and_syncs_the_workspace(self, workspace: Path, runs: list[Run]) -> None:
        with context(chdir=workspace, dry_run=True):
            _MemberSpace().update(include=["uv-upgrade"])

        assert _uv_runs(runs) == [
            Run("uv lock --upgrade", None),
            Run("uv sync --all-extras --all-groups --all-packages", None),
        ]


class TestStandaloneProjectInSubfolder:
    @pytest.fixture
    def project(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
        (tmp_path / "python").mkdir()
        (tmp_path / "python" / "pyproject.toml").write_text(_MEMBER_PYPROJECT)
        monkeypatch.chdir(tmp_path)
        return tmp_path

    def test_install_syncs_the_project_folder(self, project: Path) -> None:
        with context(chdir=project):
            commands = _MemberSpace()._get_install_commands()

        assert "uv sync --all-extras --all-groups --frozen --directory python" in commands

    def test_ci_caches_project_venv_and_hashes_project_lockfile(self, project: Path) -> None:
        with context(chdir=project):
            space = _MemberSpace()
            paths, key_files = space._get_ci_cache_paths(), space._get_ci_cache_key_files()

        assert "${{ github.workspace }}/python/.venv" in paths
        assert "${{ github.workspace }}/.venv" not in paths
        assert "python/uv.lock" in key_files
        assert "uv.lock" not in key_files


class TestNoProjectDir:
    @pytest.fixture
    def project(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
        (tmp_path / "pyproject.toml").write_text(_MEMBER_PYPROJECT)
        (tmp_path / "tests" / "unit").mkdir(parents=True)
        monkeypatch.chdir(tmp_path)
        return tmp_path

    def test_runs_everything_at_the_bakebook_root(self, project: Path, runs: list[Run]) -> None:
        with context(chdir=project, dry_run=True):
            space = PythonSpace()
            space.lint(slow=1, include=_PYTHON_LINT_STEPS)
            space.test()
            space.version("9.9.9")

        assert {run.cwd for run in _uv_runs(runs)} == {None}
        assert _pytest_runs(runs)[0].cmd.startswith("uv run pytest tests/unit/ --cov=src ")
        assert Run("uv version 9.9.9", None) in runs

    def test_install_and_ci_match_bakelib(self, project: Path) -> None:
        with context(chdir=project):
            space = PythonSpace()

            assert "uv sync --all-extras --all-groups --frozen" in space._get_install_commands()
            assert "${{ github.workspace }}/.venv" in space._get_ci_cache_paths()
            assert "uv.lock" in space._get_ci_cache_key_files()

    def test_reads_version(self, project: Path) -> None:
        with context(chdir=project):
            assert PythonSpace()._version == "1.2.3"
