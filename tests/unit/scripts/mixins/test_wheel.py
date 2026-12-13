import json
import subprocess
import zipfile
from pathlib import Path
from typing import Any

import pytest
from bake import Context, context
from bakelib import BunSpace

from scripts.mixins.wheel import WheelMixin
from tests.unit.conftest import Run

_MANIFESTS = {
    "rust/Cargo.toml": '[package]\nname = "zerv"\nversion = "1.2.3"\n',
    "pyproject.toml": '[tool.uv]\npackage = false\n\n[tool.uv.workspace]\nmembers = ["python"]\n',
    "python/pyproject.toml": (
        '[project]\nname = "zerv-version"\nversion = "1.2.3"\nrequires-python = ">=3.11"\n'
    ),
    "nodejs/package.json": json.dumps({"name": "zerv-version", "version": "1.2.3"}, indent=4)
    + "\n",
}
_BUILD_OUTPUTS = ("dist/old.whl", "target/package/old.crate", "python/src/zerv.data/scripts/zerv")
_LINUX_GNU = "x86_64-unknown-linux-gnu"
_LINUX_MUSL = "x86_64-unknown-linux-musl"


class _Bakebook(WheelMixin, BunSpace):
    rust_project_dir = "rust"
    python_project_dir = "python"
    node_project_dir = "nodejs"


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    for name, content in {**_MANIFESTS, **dict.fromkeys(_BUILD_OUTPUTS, "stale")}.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(content)
    monkeypatch.chdir(tmp_path)
    return tmp_path


def _snapshot(project: Path) -> dict[str, str]:
    return {
        path.relative_to(project).as_posix(): path.read_text()
        for path in sorted(project.rglob("*"))
        if path.is_file()
    }


def _fake_wheel(dist: Path) -> None:
    dist.mkdir(exist_ok=True)
    with zipfile.ZipFile(dist / "zerv_version-1.2.3-py3-none-any.whl", "w") as wheel:
        wheel.writestr("zerv_version-1.2.3.data/scripts/zerv", "binary")


@pytest.fixture
def maturin_writes_wheel(project: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def run(_self: Context, cmd: Any, **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        if cmd.startswith("maturin build"):
            _fake_wheel(project / "dist")
        # the build-version context reads the version before it sets one
        stdout = "zerv-version 1.2.3" if cmd == "uv version" else ""
        return subprocess.CompletedProcess(args=cmd, returncode=0, stdout=stdout, stderr="")

    monkeypatch.setattr(Context, "run", run)


class TestBuild:
    @pytest.mark.parametrize("target", [None, _LINUX_GNU, _LINUX_MUSL])
    def test_dry_run_changes_nothing_on_disk(self, project: Path, target: str | None) -> None:
        before = _snapshot(project)

        with context(chdir=project, dry_run=True):
            _Bakebook().build(version="9.9.9", target=target)

        assert _snapshot(project) == before

    @pytest.mark.parametrize(
        ("target", "steps"),
        [
            (None, ["clean-dist", "clean-data", "maturin-build", "sdist", "extract-bin"]),
            (
                _LINUX_GNU,
                [
                    "rust-target",
                    "clean-dist",
                    "clean-data",
                    "maturin-build",
                    "sdist",
                    "libc-check",
                    "extract-bin",
                ],
            ),
            (
                _LINUX_MUSL,
                [
                    "rust-target",
                    "clean-dist",
                    "clean-data",
                    "maturin-build",
                    "libc-check",
                    "extract-bin",
                ],
            ),
            (
                "aarch64-apple-darwin",
                ["rust-target", "clean-dist", "clean-data", "maturin-build", "extract-bin"],
            ),
        ],
    )
    def test_steps_by_target(self, project: Path, target: str | None, steps: list[str]) -> None:
        with context(chdir=project, dry_run=True):
            planned = _Bakebook()._get_build_steps("9.9.9", target=target)

        assert sorted(planned) == sorted(steps)

    @pytest.mark.usefixtures("maturin_writes_wheel")
    def test_clears_dist_and_data_and_builds_the_wheel(self, project: Path) -> None:
        with context(chdir=project):
            _Bakebook().build(version="1.2.3")

        assert sorted(p.name for p in (project / "dist").iterdir()) == [
            "zerv_version-1.2.3-py3-none-any.whl"
        ]
        assert not (project / "python/src/zerv.data").exists()

    @pytest.mark.usefixtures("maturin_writes_wheel")
    def test_extracts_the_binary_outside_dist(self, project: Path) -> None:
        with context(chdir=project):
            _Bakebook().build(version="1.2.3")

        assert (project / "bin" / "zerv").read_text() == "binary"


class TestDeploy:
    @pytest.mark.parametrize("registry", ["crates", "pypi", "test-pypi"])
    def test_dry_run_changes_nothing_on_disk(self, project: Path, registry: str) -> None:
        before = _snapshot(project)

        with context(chdir=project, dry_run=True):
            _Bakebook().deploy(registry=registry, version="9.9.9")

        assert _snapshot(project) == before

    def test_default_registry_is_test_pypi(self, project: Path, runs: list[Run]) -> None:
        with context(chdir=project, dry_run=True):
            _Bakebook().deploy()

        assert runs[-1].cmd == "uv publish --trusted-publishing always --index test-pypi"

    def test_pypi_deploy_needs_no_version(self, project: Path, runs: list[Run]) -> None:
        with context(chdir=project, dry_run=True):
            _Bakebook().deploy(registry="pypi")

        assert runs == [Run("uv publish --trusted-publishing always", None)]
