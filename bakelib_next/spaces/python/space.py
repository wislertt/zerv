import sys
import tomllib
from functools import partial
from pathlib import Path
from typing import Any, ClassVar

from bake import StrOrNoneCompletedProcess
from bakelib.spaces.base import LintSteps, UpdateSteps

from bakelib_next._compat import PythonSpaceCompat
from bakelib_next.spaces.base import _LintSpace
from bakelib_next.utils import folder_and_parents, in_project_dir, project_cwd, swap

PYPROJECT_TOML = "pyproject.toml"
UV_LOCK = "uv.lock"
VENV = ".venv"
UV_SYNC = "uv sync --all-extras --all-groups"
UV_SYNC_FROZEN = f"{UV_SYNC} --frozen"
WORKSPACE = "${{ github.workspace }}"


class PythonSpace(PythonSpaceCompat, _LintSpace):
    # the Python project's folder, relative to the bakebook; "." keeps it at the bakebook's root
    python_project_dir: ClassVar[str] = "."

    def _python_run(self, cmd: str, **kwargs: Any) -> StrOrNoneCompletedProcess:
        return self.ctx.run(cmd, cwd=project_cwd(self.python_project_dir), **kwargs)

    def _python_path(self, name: str) -> Path:
        return Path(in_project_dir(self.python_project_dir, name))

    def _uv_root(self) -> str:
        # uv's own lookup: the nearest pyproject.toml at or above the project with a workspace
        for directory in folder_and_parents(self.python_project_dir):
            pyproject = directory / PYPROJECT_TOML
            if not pyproject.exists():
                continue
            if "workspace" in tomllib.loads(pyproject.read_text()).get("tool", {}).get("uv", {}):
                return directory.as_posix()
        return Path(self.python_project_dir or ".").as_posix()

    def _is_uv_workspace_member(self) -> bool:
        return Path(self._uv_root()) != Path(self.python_project_dir or ".")

    def _uv_sync(self, *, frozen: bool) -> str:
        cmd = UV_SYNC_FROZEN if frozen else UV_SYNC
        if (directory := project_cwd(self._uv_root())) is not None:
            cmd += f" --directory {directory}"
        # from a member, a plain sync would drop the other members and the root's groups
        if self._is_uv_workspace_member():
            cmd += " --all-packages"
        return cmd

    def _uv_version_command(self, value: str) -> str:
        # syncing from a member would drop the rest of the workspace from the shared venv
        no_sync = " --no-sync" if self._is_uv_workspace_member() else ""
        return f"uv version {value}{no_sync}"

    def _get_required_cli_tools(self) -> dict[str, set[Path] | None]:
        tools = super()._get_required_cli_tools()
        venv = Path.cwd() / in_project_dir(self._uv_root(), VENV)
        venv_bin = venv / ("Scripts" if sys.platform == "win32" else "bin")
        return {**tools, "python": {venv_bin}, ".venv/bin/python": {venv_bin}}

    def _get_lint_steps(self) -> LintSteps:
        cwd = project_cwd(self.python_project_dir)
        formatter = partial(self._command_lint_step, tier="fast", at="format", cwd=cwd)
        check = partial(self._command_lint_step, tier="fast", at="check", parallel=True, cwd=cwd)
        return (
            super()
            ._get_lint_steps()
            .replace(
                "toml-sort-pyproject",
                formatter(
                    "uv run toml-sort --sort-inline-arrays --in-place "
                    "--sort-first=project,dependency-groups pyproject.toml"
                ),
            )
            .replace("ruff-format", formatter("uv run ruff format --exit-non-zero-on-format ."))
            .replace("ruff-check", formatter("uv run ruff check --fix --exit-non-zero-on-fix ."))
            .replace("ty", check("uv run ty check --error-on-warning --no-progress ."))
            .replace("deptry", check("uv run deptry ."))
        )

    def _get_install_commands(self) -> list[str]:
        sync = self._uv_sync(frozen=True)
        return [sync if cmd == UV_SYNC_FROZEN else cmd for cmd in super()._get_install_commands()]

    def _get_update_steps(self) -> UpdateSteps:
        return super()._get_update_steps().replace("uv-upgrade", run=self._upgrade_dependencies)

    def _upgrade_dependencies(self) -> None:
        self.ctx.run("uv lock --upgrade", cwd=project_cwd(self._uv_root()))
        self.ctx.run(self._uv_sync(frozen=False))

    def _get_ci_cache_paths(self) -> set[str]:
        venv = f"{WORKSPACE}/{in_project_dir(self._uv_root(), VENV)}"
        return swap(super()._get_ci_cache_paths(), f"{WORKSPACE}/{VENV}", venv)

    def _get_ci_cache_key_files(self) -> set[str]:
        lockfile = in_project_dir(self._uv_root(), UV_LOCK)
        return swap(super()._get_ci_cache_key_files(), UV_LOCK, lockfile)


__all__ = ["PythonSpace"]
