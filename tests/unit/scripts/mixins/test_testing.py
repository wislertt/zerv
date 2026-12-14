from pathlib import Path

import pytest
from bake import bake_settings, context

from scripts.mixins.testing import ZervTestMixin
from tests.unit.conftest import Run


class _Bakebook(ZervTestMixin):
    rust_project_dir = "rust"
    python_project_dir = "python"
    node_project_dir = "nodejs"


class TestTestSteps:
    def test_tiers_of_each_suite(self, tmp_path: Path) -> None:
        with context(chdir=tmp_path):
            steps = _Bakebook()._get_test_steps()

        assert {name: step.tier for name, step in steps.items() if step.at == "test"} == {
            "rust-crate": "integration",
            "python-package": "unit",
            "bakefile-scripts": "unit",
            "npm-package": "unit",
        }

    @pytest.mark.parametrize(
        ("ci", "install"),
        [
            (True, "bun install --frozen-lockfile --cwd nodejs --ignore-scripts"),
            (False, "bun install --frozen-lockfile --cwd nodejs"),
        ],
    )
    def test_ci_install_skips_dependency_lifecycle_scripts(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        runs: list[Run],
        ci: bool,
        install: str,
    ) -> None:
        monkeypatch.setattr(bake_settings, "ci", ci)

        with context(chdir=tmp_path, dry_run=True):
            _Bakebook().test(no_tiers=True, include=["bun-install"])

        assert runs == [Run(install, None)]
