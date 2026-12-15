import json
import os
import shlex
import subprocess
import tarfile
import time
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar, Literal, get_args

import typer
from bake import console
from bakelib.spaces.lib.publisher import Publisher

if TYPE_CHECKING:
    import zerv
    from bake.cli.common.context import Context

NpmRegistry = Literal["local-npm", "npm"]
LOCAL_NPM, NPM = get_args(NpmRegistry)
PRERELEASE_TAG = "pre-release"
RELEASE_TAG = "latest"
# trusted publishing needs this npm CLI or later
MIN_NPM_CLI = (11, 5, 1)
MIN_NPM_CLI_TEXT = ".".join(map(str, MIN_NPM_CLI))
# GitHub Actions names the event that started the run here
GITHUB_EVENT_NAME = "GITHUB_EVENT_NAME"
PULL_REQUEST_EVENT = "pull_request"
# the npm error code of a package that has no such name: an answer, not a failed lookup
NOT_FOUND = "E404"
# npm accepts a publish with 202 and serves it minutes later; a phase waits for the one before
VISIBLE_POLL_SECONDS = 10
VISIBLE_TIMEOUT_SECONDS = 600


def dist_tag(version: str) -> str:
    return PRERELEASE_TAG if "-" in version.split("+")[0] else RELEASE_TAG


def refuse_build_metadata(version: str) -> None:
    if "+" in version:
        console.error(
            f"{version} has + build metadata, which npm drops: two builds would collide on one "
            "npm version. Pass a version without it.",
            markup=False,
        )
        raise typer.Exit(1)


def refuse_release_on_pull_request(version: str) -> None:
    """`latest` moves only from the default branch: a pull_request run publishes prereleases."""
    if dist_tag(version) == RELEASE_TAG and os.environ.get(GITHUB_EVENT_NAME) == PULL_REQUEST_EVENT:
        console.error(
            f"{version} would publish under {RELEASE_TAG} from a {PULL_REQUEST_EVENT} run, which "
            "would move what users install by default. Publish a prerelease version instead.",
            markup=False,
        )
        raise typer.Exit(1)


def require_npm_cli(ctx: "Context") -> None:
    # read-only, so a dry run checks the npm a real run would use
    result = ctx.run(["npm", "--version"], capture_output=True, stream=False, dry_run=False)
    found = (result.stdout or "").strip()
    try:
        parsed = tuple(int(part) for part in found.split("-")[0].split("."))
    except ValueError:
        parsed = ()
    if parsed < MIN_NPM_CLI:
        console.error(
            f"npm {found or '(no version)'} is older than {MIN_NPM_CLI_TEXT}, which trusted "
            "publishing needs. Install node from mise (`mise install`) so npm comes with it.",
            markup=False,
        )
        raise typer.Exit(1)
    console.echo(f"npm {found} (>= {MIN_NPM_CLI_TEXT})", highlight=False)


def tarball_spec(tarball: Path) -> tuple[str, str]:
    with tarfile.open(tarball) as tar:
        member = tar.extractfile("package/package.json")
        if member is None:
            console.error(f"{tarball} has no package/package.json.", markup=False)
            raise typer.Exit(1)
        manifest = json.loads(member.read())
    return manifest["name"], manifest["version"]


@dataclass
class PhaseReport:
    uploaded: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    planned: list[str] = field(default_factory=list)

    def summary(self) -> str:
        if self.planned:
            return f"{len(self.planned)} to publish, dry run"
        return f"{len(self.uploaded)} uploaded, {len(self.skipped)} skipped"


class NpmPublisher(Publisher):
    """Publisher for npm registries: uploads Publish phases of tarballs, skipping what is there."""

    valid_registries: tuple[str, ...] = get_args(NpmRegistry)
    version_format: ClassVar["zerv.OutputFormat"] = "semver"
    needs_version: ClassVar[bool] = True

    def _upload_command(self, *, token: bool, check: bool) -> str:
        _ = token
        return "npm publish --dry-run" if check else "npm publish"

    def _token_env(self, token: str) -> dict[str, str]:
        return {"NODE_AUTH_TOKEN": token}

    def _is_already_exists_error(self, result: subprocess.CompletedProcess[str]) -> bool:
        # never read from error text: the registries word it differently, so ask before uploading
        _ = result
        return False

    def _is_auth_failure(self, result: subprocess.CompletedProcess[str]) -> bool:
        return result.returncode != 0 and any(
            code in result.stderr for code in ("E401", "E403", "ENEEDAUTH")
        )

    def has_version(self, ctx: "Context", name: str, version: str, npm_args: Sequence[str]) -> bool:
        result = ctx.run(
            ["npm", "view", f"{name}@{version}", "version", "--prefer-online", *npm_args],
            check=False,
            capture_output=True,
            stream=False,
            # a missing version exits 1 with E404, an answer and not a failure to show
            echo=False,
        )
        if result.returncode == 0:
            # an unknown version of a known package answers nothing, exit 0
            return (result.stdout or "").strip() == version
        stderr = (result.stderr or "").strip()
        if NOT_FOUND in stderr:
            return False
        console.error(
            f"Looking up {name}@{version} on {self.registry} failed, so whether to upload it is "
            f"unknown:\n{stderr or f'npm view exited {result.returncode}'}",
            markup=False,
        )
        raise typer.Exit(1)

    def publish_phases(
        self,
        ctx: "Context",
        phases: Sequence[Sequence[Path]],
        version: str,
        npm_args: Sequence[str],
        *,
        limit: int | None = None,
        dry_run: bool = False,
    ) -> PhaseReport:
        report = PhaseReport()
        tag = dist_tag(version)
        remaining = sum(len(phase) for phase in phases) if limit is None else limit
        for index, phase in enumerate(phases):
            published: list[str] = []
            for tarball in phase[:remaining]:
                name, packed = tarball_spec(tarball)
                spec = f"{name}@{packed}"
                if packed != version:
                    console.error(
                        f"{tarball.name} holds {spec}, not version {version}.", markup=False
                    )
                    raise typer.Exit(1)
                published.append(name)
                self._publish_tarball(
                    ctx, tarball, name, spec, version, tag, npm_args, report, dry_run=dry_run
                )
            remaining -= len(published)
            is_last = index == len(phases) - 1
            if not dry_run and not is_last and remaining > 0:
                self.wait_until_served(ctx, published, version, npm_args)
        return report

    def _publish_tarball(
        self,
        ctx: "Context",
        tarball: Path,
        name: str,
        spec: str,
        version: str,
        tag: str,
        npm_args: Sequence[str],
        report: PhaseReport,
        *,
        dry_run: bool,
    ) -> None:
        # without ./ or an absolute path npm reads a tarball path as a GitHub shorthand
        command = ["npm", "publish", tarball.resolve().as_posix(), "--tag", tag, *npm_args]
        if dry_run:
            console.echo(f"Would publish {spec} under {tag}", highlight=False)
            console.echo(f"  {shlex.join(command)}", highlight=False)
            report.planned.append(spec)
            return
        if self.has_version(ctx, name, version, npm_args):
            console.echo(f"Skipped {spec}: already on {self.registry}", highlight=False)
            report.skipped.append(spec)
            return
        result = ctx.run(command, check=False, capture_output=True)
        if result.returncode != 0:
            # a re-run inside npm's publish lag sees the version missing, then npm refuses it
            if self.has_version(ctx, name, version, npm_args):
                console.echo(f"Skipped {spec}: already on {self.registry}", highlight=False)
                report.skipped.append(spec)
                return
            console.error(f"Publishing {spec} to {self.registry} failed.", markup=False)
            raise typer.Exit(1)
        console.echo(f"Uploaded {spec} under {tag}", highlight=False)
        report.uploaded.append(spec)

    def wait_until_served(
        self, ctx: "Context", names: Sequence[str], version: str, npm_args: Sequence[str]
    ) -> None:
        console.echo(
            f"Waiting for {len(names)} packages at {version} to show on {self.registry}",
            highlight=False,
        )
        missing = list(names)
        waited = 0
        while True:
            missing = [
                name for name in missing if not self.has_version(ctx, name, version, npm_args)
            ]
            if not missing:
                return
            if waited >= VISIBLE_TIMEOUT_SECONDS:
                console.error(
                    f"{', '.join(missing)} at {version} not served after {waited}s, so the next "
                    "phase is not published. Re-run the job once npm serves them.",
                    markup=False,
                )
                raise typer.Exit(1)
            console.echo(
                f"{len(missing)} not served yet, checking again in {VISIBLE_POLL_SECONDS}s",
                highlight=False,
            )
            time.sleep(VISIBLE_POLL_SECONDS)
            waited += VISIBLE_POLL_SECONDS


__all__ = [
    "GITHUB_EVENT_NAME",
    "LOCAL_NPM",
    "MIN_NPM_CLI_TEXT",
    "NPM",
    "PULL_REQUEST_EVENT",
    "NpmPublisher",
    "NpmRegistry",
    "PhaseReport",
    "dist_tag",
    "refuse_build_metadata",
    "refuse_release_on_pull_request",
    "require_npm_cli",
]
