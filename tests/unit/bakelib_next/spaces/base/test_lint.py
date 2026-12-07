from pathlib import Path

from bake import context
from bakelib.spaces.base import BaseSpace

from bakelib_next.spaces.base import _LintSpace
from tests.unit.bakelib_next.conftest import Run


class TestCommandLintStep:
    def test_runs_in_given_working_directory(self, tmp_path: Path, runs: list[Run]) -> None:
        step = _LintSpace()._command_lint_step("cargo sort", at="format", cwd="rust")

        with context(chdir=tmp_path, dry_run=True):
            step.run()

        assert runs == [Run("cargo sort", "rust")]

    def test_without_working_directory_runs_like_bakelib(
        self, tmp_path: Path, runs: list[Run]
    ) -> None:
        staged = _LintSpace()._command_lint_step("cargo sort", at="format", parallel=True)
        plain = BaseSpace()._command_lint_step("cargo sort", at="format", parallel=True)

        with context(chdir=tmp_path, dry_run=True):
            staged.run()
            plain.run()

        assert runs[0] == runs[1] == Run("cargo sort", None)
        assert (staged.at, staged.tier, staged.parallel) == (plain.at, plain.tier, plain.parallel)
