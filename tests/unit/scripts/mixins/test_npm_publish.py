import io
import json
import subprocess
import tarfile
import zipfile
from pathlib import Path
from typing import Any

import pytest
import typer
from bake import Context, context
from bake.ui.logger.capsys import strip_ansi

from scripts.mixins.npm import NpmMixin
from scripts.mixins.wheel import BUILD_TARGETS, WheelMixin

MAIN = "zerv-version"
# the spec's Platform packages, in the order platforms.ts lists them
PLATFORMS = [
    "@wisl/zerv-linux-x64",
    "@wisl/zerv-linux-arm64",
    "@wisl/zerv-linux-x64-musl",
    "@wisl/zerv-linux-arm64-musl",
    "@wisl/zerv-darwin-x64",
    "@wisl/zerv-darwin-arm64",
    "@wisl/zerv-win32-x64",
    "@wisl/zerv-win32-arm64",
]
_MANIFESTS = {
    "rust/Cargo.toml": '[package]\nname = "zerv"\nversion = "1.2.3"\n',
    "pyproject.toml": '[tool.uv]\npackage = false\n\n[tool.uv.workspace]\nmembers = ["python"]\n',
    "python/pyproject.toml": (
        '[project]\nname = "zerv-version"\nversion = "1.2.3"\nrequires-python = ">=3.11"\n'
    ),
    "nodejs/package.json": json.dumps({"name": MAIN, "version": "0.0.0"}) + "\n",
    "nodejs/dist/index.js": "export {}\n",
}


class _Bakebook(WheelMixin, NpmMixin):
    rust_project_dir = "rust"
    python_project_dir = "python"
    node_project_dir = "nodejs"


def _write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))


def _tarball_manifest(path: Path) -> dict[str, Any]:
    with tarfile.open(path) as tar:
        member = tar.extractfile("package/package.json")
        assert member is not None
        return json.loads(member.read())


class FakeNpm:
    """The npm and docker CLIs over one registry: answers lookups and records each publish."""

    def __init__(self) -> None:
        self.registry: dict[str, str] = {}
        self.uploads: list[tuple[str, str]] = []
        self.attempts: list[str] = []
        self.containers: set[str] = set()
        self.failing: set[str] = set()
        self.commands: list[list[str]] = []
        self.broken_bin = False
        self.cli_version = "11.21.3"

    def run(self, ctx: Context, cmd: Any, **kwargs: Any) -> subprocess.CompletedProcess[str]:
        args = cmd.split() if isinstance(cmd, str) else [str(part) for part in cmd]
        self.commands.append(args)
        # dry_run=False runs a read-only command even in a dry run
        if ctx.obj.dry_run and kwargs.get("dry_run") is not False:
            return self._done(args)
        cwd = Path(kwargs.get("cwd") or ".")
        match args:
            case ["npm", "--version"]:
                return self._done(args, f"{self.cli_version}\n")
            case ["node", script, *rest] if script.endswith("platform-packages.ts"):
                self._platform_packages(dict(zip(rest[::2], rest[1::2], strict=True)))
            case ["npm", "pack", "--json", "--pack-destination", out, *dirs]:
                return self._done(args, json.dumps([self._pack(cwd / d, cwd / out) for d in dirs]))
            case ["npm", "view", spec, "version", *_]:
                return self._done(args, f"{self.registry[spec]}\n" if spec in self.registry else "")
            case ["npm", "publish", tarball, "--tag", tag, *_]:
                return self._publish(args, cwd / tarball, tag)
            case ["docker", "run", *rest]:
                self.containers.add(rest[rest.index("--name") + 1])
            case ["docker", "rm", "--force", name]:
                self.containers.discard(name)
            case ["npx", "--no-install", "zerv", "--version"]:
                return self._done(args, "" if self.broken_bin else "zerv 1.2.3\n", code=0)
        return self._done(args)

    @property
    def uploaded(self) -> list[str]:
        return [spec for spec, _ in self.uploads]

    @staticmethod
    def _done(args: list[str], stdout: str = "", code: int = 0) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(args=args, returncode=code, stdout=stdout, stderr="")

    @staticmethod
    def _platform_packages(options: dict[str, str]) -> None:
        out, version = Path(options["--out"]), options["--version"]
        for name in PLATFORMS:
            _write_json(
                out / name.split("/")[1] / "package.json", {"name": name, "version": version}
            )
        main = Path(options["--main-package"]) / "package.json"
        _write_json(main, {**json.loads(main.read_text()), "version": version})

    @staticmethod
    def _pack(directory: Path, out: Path) -> dict[str, str]:
        manifest = json.loads((directory / "package.json").read_text())
        filename = f"{manifest['name'].lstrip('@').replace('/', '-')}-{manifest['version']}.tgz"
        data = json.dumps(manifest).encode()
        info = tarfile.TarInfo("package/package.json")
        info.size = len(data)
        out.mkdir(parents=True, exist_ok=True)
        with tarfile.open(out / filename, "w:gz") as tar:
            tar.addfile(info, io.BytesIO(data))
        return {"name": manifest["name"], "version": manifest["version"], "filename": filename}

    def _publish(
        self, args: list[str], tarball: Path, tag: str
    ) -> subprocess.CompletedProcess[str]:
        manifest = _tarball_manifest(tarball)
        spec = f"{manifest['name']}@{manifest['version']}"
        self.attempts.append(spec)
        if manifest["name"] in self.failing:
            return self._done(args, code=1)
        if spec in self.registry:
            return self._done(args, code=1)
        self.registry[spec] = manifest["version"]
        self.uploads.append((spec, tag))
        return self._done(args)


def _fake_wheel(dist: Path, binary: str) -> None:
    dist.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dist / "zerv_version-1.2.3-py3-none-any.whl", "w") as wheel:
        wheel.writestr(f"zerv_version-1.2.3.data/scripts/{binary}", "binary")


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    for name, content in _MANIFESTS.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(content)
    for leg in BUILD_TARGETS:
        assert leg.target
        binary = "zerv.exe" if "windows" in leg.target else "zerv"
        _fake_wheel(tmp_path / "artifacts" / f"dist-{leg.target}", binary)
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.fixture
def npm(monkeypatch: pytest.MonkeyPatch) -> FakeNpm:
    fake = FakeNpm()
    monkeypatch.setattr(Context, "run", lambda ctx, cmd, **kwargs: fake.run(ctx, cmd, **kwargs))
    return fake


def _deploy(project: Path, version: str, **options: Any) -> None:
    with context(chdir=project):
        _Bakebook().deploy(version, registry="verdaccio", **options)


class TestVerdaccioRehearsal:
    def test_publishes_every_platform_package_before_the_main_package(
        self, project: Path, npm: FakeNpm
    ) -> None:
        _deploy(project, "1.2.3")

        assert sorted(npm.uploaded[:8]) == sorted(f"{name}@1.2.3" for name in PLATFORMS)
        assert npm.uploaded[8:] == [f"{MAIN}@1.2.3"]

    @pytest.mark.parametrize(
        ("version", "tag"),
        [("1.2.3", "latest"), ("1.2.3-rc.1", "next"), ("0.0.1-rehearsal.1", "next")],
    )
    def test_a_prerelease_goes_under_next_and_a_release_under_latest(
        self, project: Path, npm: FakeNpm, version: str, tag: str
    ) -> None:
        _deploy(project, version)

        assert {uploaded_tag for _, uploaded_tag in npm.uploads} == {tag}
        assert len(npm.uploads) == 9

    def test_reports_a_partial_failure_then_the_rest_then_nothing(
        self, project: Path, npm: FakeNpm, capsys: pytest.CaptureFixture[str]
    ) -> None:
        _deploy(project, "1.2.3")

        output = capsys.readouterr()
        reports = [
            line.split(": ", 1)[1]
            for line in strip_ansi(output.out + output.err).splitlines()
            if line.startswith(("npm-publish-partial: ", "npm-publish: ", "npm-publish-again: "))
        ]
        assert reports == [
            "3 uploaded, 0 skipped",
            "6 uploaded, 3 skipped",
            "0 uploaded, 9 skipped",
        ]
        assert sorted(npm.attempts) == sorted(npm.uploaded)

    def test_skips_the_packages_the_registry_already_has(self, project: Path, npm: FakeNpm) -> None:
        present = [f"{name}@1.2.3" for name in PLATFORMS[:3]]
        npm.registry.update(dict.fromkeys(present, "1.2.3"))

        _deploy(project, "1.2.3")

        assert len(npm.uploaded) == 6
        assert not set(present) & set(npm.attempts)
        assert npm.uploaded[-1] == f"{MAIN}@1.2.3"

    def test_refuses_build_metadata_before_packing(self, project: Path, npm: FakeNpm) -> None:
        with pytest.raises(typer.Exit):
            _deploy(project, "1.2.3+build.5")

        assert not [cmd for cmd in npm.commands if cmd[:2] in (["npm", "pack"], ["docker", "run"])]
        assert npm.uploads == []
        assert not (project / "target").exists()

    @pytest.mark.parametrize("cli_version", ["11.5.0", "10.9.2", "9.99.99"])
    def test_refuses_an_npm_older_than_trusted_publishing_needs_before_packing(
        self, project: Path, npm: FakeNpm, cli_version: str
    ) -> None:
        npm.cli_version = cli_version

        with pytest.raises(typer.Exit):
            _deploy(project, "1.2.3")

        assert not [cmd for cmd in npm.commands if cmd[:2] in (["npm", "pack"], ["docker", "run"])]

    @pytest.mark.parametrize("cli_version", ["11.5.1", "11.21.3", "12.0.0"])
    def test_accepts_npm_from_11_5_1(self, project: Path, npm: FakeNpm, cli_version: str) -> None:
        npm.cli_version = cli_version

        _deploy(project, "1.2.3")

        assert len(npm.uploaded) == 9

    def test_a_dry_run_reads_the_npm_cli_version_and_uploads_nothing(
        self, project: Path, npm: FakeNpm, capsys: pytest.CaptureFixture[str]
    ) -> None:
        with context(chdir=project, dry_run=True):
            _Bakebook().deploy("1.2.3", registry="verdaccio")

        output = capsys.readouterr()
        assert "npm 11.21.3 (>= 11.5.1)" in strip_ansi(output.out + output.err)
        assert npm.uploads == []

    def test_removes_the_container_after_a_failed_step(self, project: Path, npm: FakeNpm) -> None:
        npm.failing.add(PLATFORMS[4])

        with pytest.raises(typer.Exit):
            _deploy(project, "1.2.3")

        assert any(cmd[:2] == ["docker", "run"] for cmd in npm.commands)
        assert npm.containers == set()
        assert f"{MAIN}@1.2.3" not in npm.uploaded

    def test_fails_when_the_installed_package_does_not_run(
        self, project: Path, npm: FakeNpm
    ) -> None:
        npm.broken_bin = True

        with pytest.raises(typer.Exit):
            _deploy(project, "1.2.3")

        assert npm.containers == set()

    def test_plan_lists_the_rehearsal_steps_in_order_and_runs_nothing(
        self, project: Path, npm: FakeNpm, capsys: pytest.CaptureFixture[str]
    ) -> None:
        _deploy(project, "1.2.3", plan=True)

        output = strip_ansi(capsys.readouterr().out)
        steps = [
            "npm-version-check",
            "npm-cli-check",
            "npm-pack",
            "verdaccio-start",
            "npm-publish-partial",
            "npm-publish",
            "npm-publish-again",
            "npm-rehearse",
        ]
        positions = [output.find(f" {step} ") for step in steps]
        assert -1 not in positions
        assert positions == sorted(positions)
        assert "Removes the Verdaccio container" in output
        assert npm.commands == []
