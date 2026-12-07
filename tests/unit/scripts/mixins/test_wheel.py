import json
import subprocess
import zipfile
from pathlib import Path
from typing import Any

import pytest
from bake import Context, context

from bakelib_next import BunSpace
from scripts.mixins.wheel import WheelMixin
from tests.unit.bakelib_next.conftest import Run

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
        return subprocess.CompletedProcess(args=cmd, returncode=0, stdout="", stderr="")

    monkeypatch.setattr(Context, "run", run)


class TestPublish:
    @pytest.mark.parametrize(
        ("registry", "target"),
        [
            ("crates", None),
            ("pypi", None),
            ("test-pypi", None),
            ("pypi", _LINUX_GNU),
            ("pypi", _LINUX_MUSL),
        ],
    )
    def test_dry_run_changes_nothing_on_disk(
        self, project: Path, registry: str, target: str | None
    ) -> None:
        before = _snapshot(project)

        with context(chdir=project, dry_run=True):
            _Bakebook().publish(registry=registry, version="9.9.9", target=target)

        assert _snapshot(project) == before

    def test_pre_publish_setup_clears_build_outputs(self, project: Path, runs: list[Run]) -> None:
        with context(chdir=project):
            _Bakebook()._pre_publish_setup()

        assert not any((project / name).exists() for name in _BUILD_OUTPUTS)
        assert runs[0].cmd == "maturin develop"


class TestBuild:
    @pytest.mark.parametrize("target", [None, _LINUX_GNU, _LINUX_MUSL])
    def test_dry_run_changes_nothing_on_disk(self, project: Path, target: str | None) -> None:
        before = _snapshot(project)

        with context(chdir=project, dry_run=True):
            _Bakebook().build(target=target)

        assert _snapshot(project) == before

    @pytest.mark.usefixtures("maturin_writes_wheel")
    def test_replaces_dist_with_the_extracted_binary(self, project: Path) -> None:
        with context(chdir=project):
            binary = _Bakebook().build()

        assert binary == Path("dist/zerv")
        assert (project / "dist" / "zerv").read_text() == "binary"
        assert not (project / "dist" / "old.whl").exists()
