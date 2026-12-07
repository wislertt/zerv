from pathlib import Path

import pytest
from bake import bake_settings, context

from scripts.mixins.npm import NpmMixin, _normalize_lcov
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


def test_normalize_lcov_prefixes_paths_and_drops_shebang_line(tmp_path: Path) -> None:
    package = tmp_path / "nodejs"
    (package / "src").mkdir(parents=True)
    (package / "src" / "cli.ts").write_text("#!/usr/bin/env node\nrun()\n")
    (package / "src" / "lib.ts").write_text("export {}\n")
    lcov = tmp_path / "lcov.info"
    lcov.write_text(
        "SF:src/cli.ts\nDA:1,0\nDA:2,3\nLF:2\nLH:1\nend_of_record\n"
        "SF:src/lib.ts\nDA:1,0\nLF:1\nLH:0\nend_of_record\n"
    )

    _normalize_lcov(lcov, package)

    assert lcov.read_text() == (
        f"SF:{(package / 'src/cli.ts').as_posix()}\nDA:2,3\nLF:1\nLH:1\nend_of_record\n"
        f"SF:{(package / 'src/lib.ts').as_posix()}\nDA:1,0\nLF:1\nLH:0\nend_of_record\n"
    )
