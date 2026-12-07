from pathlib import Path

import pytest
from bake import bake_settings, context

from scripts.mixins.npm import NpmMixin
from tests.unit.bakelib_next.conftest import Run


class _Bakebook(NpmMixin):
    node_project_dir = "nodejs"


class TestTestJs:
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
            _Bakebook().test_js()

        assert runs[0] == Run(install, None)
