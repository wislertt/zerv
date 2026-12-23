import importlib.util
import inspect
import json
import subprocess
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from bake import Context, context

from tests.unit.conftest import Run

ROOT = Path(__file__).resolve().parents[2]


def _load_root_bakefile() -> ModuleType:
    # bake loads bakefile.py by path; a distinct module name keeps it apart from the bakefile dist
    spec = importlib.util.spec_from_file_location("zerv_root_bakefile", ROOT / "bakefile.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def root_bakefile() -> ModuleType:
    return _load_root_bakefile()


@pytest.fixture
def manifests(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    (tmp_path / "rust").mkdir()
    (tmp_path / "rust" / "Cargo.toml").write_text('[package]\nname = "zerv"\nversion = "1.2.3"\n')
    (tmp_path / "pyproject.toml").write_text(
        '[tool.uv]\npackage = false\n\n[tool.uv.workspace]\nmembers = ["python"]\n'
    )
    (tmp_path / "python").mkdir()
    (tmp_path / "python" / "pyproject.toml").write_text(
        '[project]\nname = "zerv-version"\nversion = "1.2.3"\nrequires-python = ">=3.11"\n'
    )
    (tmp_path / "nodejs").mkdir()
    (tmp_path / "nodejs" / "package.json").write_text(
        json.dumps({"name": "zerv-version", "version": "1.2.3"}, indent=4) + "\n"
    )
    monkeypatch.chdir(tmp_path)
    return tmp_path


class TestVersion:
    def test_agreeing_manifests_give_one_version(
        self, root_bakefile: ModuleType, manifests: Path
    ) -> None:
        with context(chdir=manifests):
            assert root_bakefile.MyBakebook()._version == "1.2.3"

    def test_dry_run_leaves_every_manifest_unchanged(
        self, root_bakefile: ModuleType, manifests: Path
    ) -> None:
        paths = ("rust/Cargo.toml", "python/pyproject.toml", "nodejs/package.json")
        before = {path: (manifests / path).read_text() for path in paths}

        with context(chdir=manifests, dry_run=True):
            root_bakefile.MyBakebook().version("9.9.9")

        assert {path: (manifests / path).read_text() for path in paths} == before

    def test_sets_every_manifest(self, root_bakefile: ModuleType, manifests: Path) -> None:
        with context(chdir=manifests):
            root_bakefile.MyBakebook().version("9.9.9")

            assert root_bakefile.MyBakebook()._version == "9.9.9"

    def test_npm_package_at_another_version_fails(
        self, root_bakefile: ModuleType, manifests: Path
    ) -> None:
        (manifests / "nodejs" / "package.json").write_text(
            json.dumps({"name": "zerv-version", "version": "1.2.4"}) + "\n"
        )

        with context(chdir=manifests), pytest.raises(ValueError, match=r"package\.json: 1\.2\.4"):
            root_bakefile.MyBakebook().version()


class TestBuild:
    def test_build_is_the_wheel_build_not_the_package_json_script(
        self, root_bakefile: ModuleType
    ) -> None:
        assert "target" in inspect.signature(root_bakefile.MyBakebook().build).parameters


class TestLint:
    def test_lint_checks_the_crate_allowlist(
        self, root_bakefile: ModuleType, manifests: Path, runs: list[Run]
    ) -> None:
        with context(chdir=manifests, dry_run=True):
            root_bakefile.MyBakebook().lint(no_tiers=True, include=["crate-files"])

        assert runs == [Run("cargo package --list --allow-dirty --quiet", "rust")]


class TestCheckRegressedIn:
    @pytest.fixture
    def tag_on_origin(self, monkeypatch: pytest.MonkeyPatch) -> None:
        run = Context.run

        def without_network(self: Context, cmd: Any, **kwargs: Any) -> Any:
            if "ls-remote" in cmd:
                return subprocess.CompletedProcess(cmd, 0, "0b418cc\trefs/tags/v1.0.0\n", "")
            return run(self, cmd, **kwargs)

        monkeypatch.setattr(Context, "run", without_network)

    @pytest.mark.usefixtures("tag_on_origin")
    def test_accepts_a_version_without_a_unit(
        self, root_bakefile: ModuleType, capsys: pytest.CaptureFixture[str]
    ) -> None:
        with context(chdir=ROOT):
            root_bakefile.MyBakebook().check_regressed_in(
                title="fix: a defect", body="Regressed-in: v1.0.0"
            )

        assert "names tags on origin: v1.0.0" in "".join(capsys.readouterr())
