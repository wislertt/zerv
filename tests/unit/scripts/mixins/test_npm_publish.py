import io
import json
import subprocess
import tarfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from email.message import Message
from pathlib import Path
from typing import Any

import pytest
import typer
from bake import Context, context
from bake.ui.logger.capsys import strip_ansi
from bake.utils.settings import bake_settings
from bakelib import DeployJob

from bakefile import MyBakebook
from bakelib_next.spaces.node.npm import GITHUB_EVENT_NAME, PULL_REQUEST_EVENT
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
        # per spec, how many more registry lookups miss it before it shows: replication lag
        self.lag: dict[str, int] = {}
        self.lookups: list[str] = []
        # per spec, how many more registry lookups fail before one answers: an outage
        self.outage: dict[str, int] = {}
        self.outage_error = "503"
        self.sleeps: list[float] = []
        self.cli_version = "11.21.3"
        # stderr of every `npm view`, which then exits 1: the registry did not answer
        self.view_failure: str | None = None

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
                return self._view(args, spec)
            case ["npm", "publish", tarball, "--tag", tag, *_]:
                return self._publish(args, cwd / tarball, tag)
            case ["docker", "run", *rest]:
                self.containers.add(rest[rest.index("--name") + 1])
            case ["docker", "rm", "--force", name]:
                self.containers.discard(name)
            case ["node", "--input-type=module", "-e", snippet] if "PLATFORM_TARGETS" in snippet:
                return self._done(args, json.dumps(PLATFORMS) + "\n")
            case ["npx", "--no-install", "zerv", "--version"]:
                return self._done(args, "" if self.broken_bin else "zerv 1.2.3\n", code=0)
        return self._done(args)

    def urlopen(self, request: urllib.request.Request, **_: Any) -> io.BytesIO:
        url = request.full_url
        prefix = "https://registry.npmjs.org/"
        assert url.startswith(prefix), url
        name, version = urllib.parse.unquote(url.removeprefix(prefix)).rsplit("/", 1)
        spec = f"{name}@{version}"
        self.lookups.append(spec)
        if self.outage.get(spec, 0) > 0:
            self.outage[spec] -= 1
            if self.outage_error == "network":
                raise urllib.error.URLError("Connection reset by peer")
            raise urllib.error.HTTPError(url, 503, "Service Unavailable", Message(), None)
        if self.lag.get(spec, 0) > 0:
            self.lag[spec] -= 1
        elif spec in self.registry:
            return io.BytesIO(json.dumps({"name": name, "version": version}).encode())
        raise urllib.error.HTTPError(url, 404, "Not Found", Message(), None)

    @property
    def uploaded(self) -> list[str]:
        return [spec for spec, _ in self.uploads]

    @staticmethod
    def _done(
        args: list[str], stdout: str = "", code: int = 0, stderr: str = ""
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(args=args, returncode=code, stdout=stdout, stderr=stderr)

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

    def _view(self, args: list[str], spec: str) -> subprocess.CompletedProcess[str]:
        if self.view_failure is not None:
            return self._done(args, code=1, stderr=self.view_failure)
        if spec in self.registry:
            return self._done(args, f"{self.registry[spec]}\n")
        name = spec.rsplit("@", 1)[0]
        if any(known.rsplit("@", 1)[0] == name for known in self.registry):
            # npm answers an unknown version of a known package with nothing, exit 0
            return self._done(args)
        return self._done(args, code=1, stderr=f"npm error code E404\nnpm error 404 '{spec}'\n")

    def sleep_for(self, seconds: float) -> None:
        self.sleeps.append(seconds)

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


@pytest.fixture(autouse=True)
def outside_a_pull_request(monkeypatch: pytest.MonkeyPatch) -> None:
    # CI runs these tests on pull_request runs, where the event would refuse a `latest` publish
    monkeypatch.delenv(GITHUB_EVENT_NAME, raising=False)


@pytest.fixture
def on_a_pull_request(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(GITHUB_EVENT_NAME, PULL_REQUEST_EVENT)


@pytest.fixture
def npm(monkeypatch: pytest.MonkeyPatch) -> FakeNpm:
    fake = FakeNpm()
    monkeypatch.setattr(Context, "run", lambda ctx, cmd, **kwargs: fake.run(ctx, cmd, **kwargs))
    monkeypatch.setattr(urllib.request, "urlopen", fake.urlopen)
    monkeypatch.setattr(time, "sleep", fake.sleep_for)
    return fake


def _deploy(project: Path, version: str, registry: str = "verdaccio", **options: Any) -> None:
    with context(chdir=project):
        _Bakebook().deploy(version, registry=registry, **options)


def _check_deploy(project: Path, version: str) -> None:
    with context(chdir=project):
        _Bakebook().check_deploy(version, registry="npm")


def _output(capsys: pytest.CaptureFixture[str]) -> list[str]:
    captured = capsys.readouterr()
    return strip_ansi(captured.out + captured.err).splitlines()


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

    def test_a_registry_dry_run_prints_the_publishes_and_starts_no_container(
        self, project: Path, npm: FakeNpm, capsys: pytest.CaptureFixture[str]
    ) -> None:
        _deploy(project, "1.2.3-rc.1", dry_run=True)

        publishes = [line for line in _output(capsys) if line.startswith("Would publish ")]
        assert len(publishes) == 9
        assert publishes[8] == f"Would publish {MAIN}@1.2.3-rc.1 under next"
        assert not [
            cmd for cmd in npm.commands if cmd[0] == "docker" or cmd[:2] == ["npm", "publish"]
        ]
        assert npm.uploads == []

    @pytest.mark.usefixtures("on_a_pull_request")
    def test_rehearses_a_latest_publish_on_a_pull_request(
        self, project: Path, npm: FakeNpm
    ) -> None:
        _deploy(project, "1.2.3")

        assert {tag for _, tag in npm.uploads} == {"latest"}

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


@pytest.fixture
def in_github_actions(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(bake_settings, "github_actions", True)


@pytest.fixture
def outside_github_actions(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(bake_settings, "github_actions", False)


class TestNpmDeploy:
    def test_a_dry_run_prints_the_nine_publishes_in_phase_order_and_uploads_nothing(
        self, project: Path, npm: FakeNpm, capsys: pytest.CaptureFixture[str]
    ) -> None:
        _deploy(project, "1.2.3-rc.1", registry="npm", dry_run=True)

        publishes = [line for line in _output(capsys) if line.startswith("Would publish ")]
        assert sorted(line.split()[2] for line in publishes[:8]) == sorted(
            f"{name}@1.2.3-rc.1" for name in PLATFORMS
        )
        assert publishes[8].split()[2] == f"{MAIN}@1.2.3-rc.1"
        assert all(line.endswith(" under next") for line in publishes)
        assert npm.uploads == []
        assert not [cmd for cmd in npm.commands if cmd[:2] == ["npm", "publish"]]

    @pytest.mark.usefixtures("in_github_actions")
    def test_uploads_to_npm_in_phase_order_skipping_what_it_has(
        self, project: Path, npm: FakeNpm
    ) -> None:
        npm.registry[f"{PLATFORMS[0]}@1.2.3"] = "1.2.3"

        _deploy(project, "1.2.3", registry="npm")

        assert len(npm.uploads) == 8
        assert npm.uploaded[-1] == f"{MAIN}@1.2.3"
        assert {tag for _, tag in npm.uploads} == {"latest"}
        assert not [cmd for cmd in npm.commands if cmd[:2] == ["docker", "run"]]

    @pytest.mark.usefixtures("in_github_actions")
    def test_a_failed_lookup_fails_the_upload_instead_of_reading_as_absent(
        self, project: Path, npm: FakeNpm, capsys: pytest.CaptureFixture[str]
    ) -> None:
        npm.view_failure = "npm error code E503\nnpm error 503 Service Unavailable\n"

        with pytest.raises(typer.Exit):
            _deploy(project, "1.2.3", registry="npm")

        assert npm.attempts == []
        assert any("E503" in line for line in _output(capsys))

    @pytest.mark.usefixtures("in_github_actions", "on_a_pull_request")
    def test_refuses_a_latest_publish_on_a_pull_request_before_packing(
        self, project: Path, npm: FakeNpm, capsys: pytest.CaptureFixture[str]
    ) -> None:
        with pytest.raises(typer.Exit):
            _deploy(project, "1.2.3", registry="npm")

        assert not [cmd for cmd in npm.commands if cmd[:2] == ["npm", "pack"]]
        assert npm.uploads == []
        assert any("latest" in line and "pull_request" in line for line in _output(capsys))

    @pytest.mark.usefixtures("in_github_actions", "on_a_pull_request")
    def test_publishes_a_prerelease_under_next_on_a_pull_request(
        self, project: Path, npm: FakeNpm
    ) -> None:
        _deploy(project, "1.2.3-rc.1", registry="npm")

        assert len(npm.uploads) == 9
        assert {tag for _, tag in npm.uploads} == {"next"}

    @pytest.mark.usefixtures("outside_github_actions")
    def test_refuses_to_upload_outside_github_actions(self, project: Path, npm: FakeNpm) -> None:
        with pytest.raises(typer.Exit):
            _deploy(project, "1.2.3", registry="npm")

        assert npm.uploads == []

    def test_refuses_build_metadata_before_packing(self, project: Path, npm: FakeNpm) -> None:
        with pytest.raises(typer.Exit):
            _deploy(project, "1.2.3+build.5", registry="npm", dry_run=True)

        assert not [cmd for cmd in npm.commands if cmd[:2] == ["npm", "pack"]]

    def test_a_dry_run_refuses_an_npm_older_than_11_5_1_before_packing(
        self, project: Path, npm: FakeNpm
    ) -> None:
        npm.cli_version = "11.5.0"

        with pytest.raises(typer.Exit):
            _deploy(project, "1.2.3", registry="npm", dry_run=True)

        assert not [cmd for cmd in npm.commands if cmd[:2] == ["npm", "pack"]]


class TestNpmCheckDeploy:
    def test_reports_every_package_present_and_passes(
        self, project: Path, npm: FakeNpm, capsys: pytest.CaptureFixture[str]
    ) -> None:
        npm.registry.update({f"{name}@1.2.3": "1.2.3" for name in [*PLATFORMS, MAIN]})

        _check_deploy(project, "1.2.3")

        present = [line for line in _output(capsys) if line.startswith("Present ")]
        assert len(present) == 9
        assert npm.sleeps == []

    def test_reports_the_missing_packages_and_fails_after_bounded_retries(
        self, project: Path, npm: FakeNpm, capsys: pytest.CaptureFixture[str]
    ) -> None:
        npm.registry[f"{MAIN}@0.0.0"] = "0.0.0"

        with pytest.raises(typer.Exit) as exit_info:
            _check_deploy(project, "0.0.0")

        lines = _output(capsys)
        assert exit_info.value.exit_code == 1
        assert [line for line in lines if line.startswith("Present ")] == [f"Present {MAIN}@0.0.0"]
        missing = [line.split()[1] for line in lines if line.startswith("Missing ")]
        assert sorted(missing) == sorted(f"{name}@0.0.0" for name in PLATFORMS)
        assert 1 <= len(npm.sleeps) <= 3
        # each retry asks again only for what was missing
        assert npm.lookups.count(f"{MAIN}@0.0.0") == 1

    def test_a_package_that_shows_up_on_a_retry_passes(
        self, project: Path, npm: FakeNpm, capsys: pytest.CaptureFixture[str]
    ) -> None:
        npm.registry.update({f"{name}@1.2.3": "1.2.3" for name in [*PLATFORMS, MAIN]})
        npm.lag[f"{MAIN}@1.2.3"] = 1

        _check_deploy(project, "1.2.3")

        lines = _output(capsys)
        assert len([line for line in lines if line.startswith("Present ")]) == 9
        assert any(line.startswith("Retrying ") for line in lines)
        assert len(npm.sleeps) == 1

    @pytest.mark.parametrize("error", ["503", "network"])
    def test_a_failed_lookup_is_retried_like_a_missing_package(
        self, project: Path, npm: FakeNpm, capsys: pytest.CaptureFixture[str], error: str
    ) -> None:
        npm.registry.update({f"{name}@1.2.3": "1.2.3" for name in [*PLATFORMS, MAIN]})
        npm.outage[f"{MAIN}@1.2.3"] = 1
        npm.outage_error = error

        _check_deploy(project, "1.2.3")

        lines = _output(capsys)
        assert len([line for line in lines if line.startswith("Present ")]) == 9
        assert len(npm.sleeps) == 1

    @pytest.mark.parametrize("error", ["503", "network"])
    def test_a_lookup_that_keeps_failing_is_reported_and_fails(
        self, project: Path, npm: FakeNpm, capsys: pytest.CaptureFixture[str], error: str
    ) -> None:
        npm.registry.update({f"{name}@1.2.3": "1.2.3" for name in [*PLATFORMS, MAIN]})
        npm.outage[f"{MAIN}@1.2.3"] = 99
        npm.outage_error = error

        with pytest.raises(typer.Exit) as exit_info:
            _check_deploy(project, "1.2.3")

        lines = _output(capsys)
        assert exit_info.value.exit_code == 1
        assert len([line for line in lines if line.startswith("Present ")]) == 8
        assert [line.split()[2] for line in lines if line.startswith("Lookup failed ")] == [
            f"{MAIN}@1.2.3:"
        ]
        assert 1 <= len(npm.sleeps) <= 3

    def test_checks_the_semver_version_npm_publishes(self, project: Path, npm: FakeNpm) -> None:
        npm.registry.update({f"{name}@1.2.3-rc.1": "1.2.3-rc.1" for name in [*PLATFORMS, MAIN]})

        _check_deploy(project, "1.2.3-rc.1")

        assert set(npm.lookups) == {f"{name}@1.2.3-rc.1" for name in [*PLATFORMS, MAIN]}


class _FlowBakebook(MyBakebook):
    """The repo's Bakebook with npm deploy jobs declared, whatever the committed workflows hold."""

    def _get_deploy_jobs(self) -> list[DeployJob]:
        return [
            DeployJob("ci", "verdaccio"),
            DeployJob("ci", "npm", when="pre-release-label", after=("verdaccio",)),
            DeployJob("cd", "verdaccio"),
            DeployJob("cd", "npm", after=("verdaccio",)),
        ]


def _rendered_job(workflow: str, name: str) -> list[str]:
    with context():
        jobs = getattr(_FlowBakebook()._get_zerv_flow_jobs(), workflow).deploy_without_env.jobs
    (job,) = [job for job in jobs if job.name == name]
    return job.text.splitlines()


class TestNpmDeployJob:
    @pytest.mark.parametrize("workflow", ["ci", "cd"])
    def test_uploads_by_trusted_publishing_after_the_rehearsal(self, workflow: str) -> None:
        lines = _rendered_job(workflow, "deploy-npm")

        (needs,) = [line for line in lines if line.startswith("needs: ")]
        assert "deploy-verdaccio" in needs
        assert "build" in needs
        permissions = lines[lines.index("permissions:") + 1 :]
        assert permissions[0] == "    contents: read"
        assert permissions[1].startswith("    id-token: write")
        assert (
            "    VERSION: ${{ fromJson(needs.zerv-versioning.outputs.versions).semver }}" in lines
        )

    def test_runs_in_ci_only_on_a_pre_release_label(self) -> None:
        lines = _rendered_job("ci", "deploy-npm")

        assert "if: ${{ needs.check-pre-release.outputs.has_label == 'true' }}" in lines
