import subprocess
from pathlib import Path
from typing import Any

import pytest
import typer
from bake import Context, context

from scripts.mixins.github_release import GitHubReleaseSpace

UPLOAD = ["gh", "release", "upload", "v1.2.3"]


class _Bakebook(GitHubReleaseSpace):
    pass


class FakeGh:
    def __init__(self, releases: set[str]) -> None:
        self.releases = releases
        self.calls: list[tuple[list[str], bool]] = []

    def run(self, ctx: Context, cmd: Any, **kwargs: Any) -> subprocess.CompletedProcess[str]:
        printed = kwargs.get("dry_run")
        if printed is None:
            printed = ctx.obj.dry_run
        self.calls.append((list(cmd), printed))
        code = 0
        if not printed and cmd[:3] == ["gh", "release", "view"] and cmd[3] not in self.releases:
            code = 1
        return subprocess.CompletedProcess(args=cmd, returncode=code, stdout="", stderr="")

    @property
    def executed(self) -> list[list[str]]:
        return [cmd for cmd, printed in self.calls if not printed]


@pytest.fixture
def gh(monkeypatch: pytest.MonkeyPatch) -> FakeGh:
    fake = FakeGh({"v1.2.3"})
    monkeypatch.setattr(Context, "run", lambda ctx, cmd, **kwargs: fake.run(ctx, cmd, **kwargs))
    return fake


@pytest.fixture
def artifacts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    files = ["artifacts/dist-a/a.whl", "artifacts/dist-b/b.tar.gz"]
    for name in files:
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(name)
    monkeypatch.chdir(tmp_path)
    return files


class TestDeploy:
    @pytest.mark.parametrize("version", ["1.2.3", "v1.2.3"])
    def test_uploads_every_artifact_to_the_release_of_the_version(
        self, tmp_path: Path, gh: FakeGh, artifacts: list[str], version: str
    ) -> None:
        with context(chdir=tmp_path):
            _Bakebook().deploy(version, registry="github-release")

        assert gh.executed == [
            ["gh", "release", "view", "v1.2.3"],
            [*UPLOAD, *artifacts, "--clobber"],
        ]

    def test_creates_a_missing_release_from_its_tag_first(
        self, tmp_path: Path, gh: FakeGh, artifacts: list[str]
    ) -> None:
        gh.releases.clear()

        with context(chdir=tmp_path):
            _Bakebook().deploy("1.2.3", registry="github-release")

        assert gh.executed[1:] == [
            [
                "gh",
                "release",
                "create",
                "v1.2.3",
                "--verify-tag",
                "--title",
                "v1.2.3",
                "--notes",
                "",
            ],
            [*UPLOAD, *artifacts, "--clobber"],
        ]

    @pytest.mark.parametrize("bake_dry_run", [False, True])
    def test_a_dry_run_only_prints_the_upload(
        self, tmp_path: Path, gh: FakeGh, artifacts: list[str], bake_dry_run: bool
    ) -> None:
        with context(chdir=tmp_path, dry_run=bake_dry_run):
            _Bakebook().deploy("1.2.3", registry="github-release", dry_run=not bake_dry_run)

        assert gh.executed == []
        assert ([*UPLOAD, *artifacts, "--clobber"], True) in gh.calls

    def test_no_assets_fails_before_any_gh_call(self, tmp_path: Path, gh: FakeGh) -> None:
        with context(chdir=tmp_path), pytest.raises(typer.Exit):
            _Bakebook().deploy("1.2.3", registry="github-release")

        assert gh.calls == []


class TestCheckDeploy:
    def test_github_release_has_no_registry_lookup_and_passes(
        self, tmp_path: Path, gh: FakeGh, capsys: pytest.CaptureFixture[str]
    ) -> None:
        with context(chdir=tmp_path):
            _Bakebook().check_deploy("1.2.3", registry="github-release")

        assert "No checks" in capsys.readouterr().out
        assert gh.calls == []
