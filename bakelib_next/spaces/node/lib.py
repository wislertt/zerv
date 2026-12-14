import time
import urllib.error
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

import typer
from bake import Step, Steps, console
from bake.ui.run.step import mark_step
from bake.utils.settings import bake_settings
from bakelib.spaces.base import RegistryJob, TokenPermission
from bakelib.spaces.lib import BaseLibSpace, Publisher

from ..lib.registry import NPM_REGISTRY, lookup_release
from .npm import (
    MIN_NPM_CLI_TEXT,
    NpmPublisher,
    PhaseReport,
    refuse_build_metadata,
    refuse_release_on_pull_request,
    require_npm_cli,
)
from .verdaccio import VERDACCIO_IMAGE, Verdaccio

VERDACCIO = "verdaccio"
NPM = "npm"
# the release binaries come from each build leg's artifact
VERDACCIO_JOB = RegistryJob({}, publisher=NpmPublisher, dist="by-target")
NPM_JOB = RegistryJob(
    {"id-token": TokenPermission("write", "upload by trusted publishing")},
    publisher=NpmPublisher,
    dist="by-target",
)
# a scoped package is private on its first publish unless told otherwise
NPM_ARGS = ("--registry", NPM_REGISTRY, "--access", "public")
NO_OIDC = (
    "npm uploads by trusted publishing, which needs the OIDC token only GitHub Actions gives "
    "a job. Pass --dry-run to see the publishes."
)
PRESENT, MISSING, LOOKUP_FAILED = "Present", "Missing", "Lookup failed"
# where a real run's Verdaccio would listen, for the commands a dry run prints
VERDACCIO_DRY_RUN_URL = "http://127.0.0.1:<port>/"
# seconds to wait before each new lookup of what is missing: the registry replicates a publish
CHECK_RETRY_DELAYS = (10, 20)
# a run killed after this many uploads leaves the first Publish phase half done
PARTIAL_UPLOADS = 3


@dataclass
class _Rehearsal:
    phases: list[list[Path]] = field(default_factory=list)


class NodeLibSpace(BaseLibSpace):
    """Publishes npm packages in Publish phases, rehearsed first on a throwaway Verdaccio.

    A downstream Space packs the tarballs in `_npm_publish_phases`, checks an install in
    `_npm_rehearse`, and names the packages of each phase in `_npm_packages` for check-deploy.
    """

    def get_publish_registries(self) -> set[str]:
        return super().get_publish_registries() | set(NpmPublisher.valid_registries)

    def get_publisher(self, registry: str) -> Publisher:
        if registry in NpmPublisher.valid_registries:
            return NpmPublisher(registry)
        return super().get_publisher(registry)

    def _get_registry_jobs(self) -> dict[str, RegistryJob]:
        return {**super()._get_registry_jobs(), VERDACCIO: VERDACCIO_JOB, NPM: NPM_JOB}

    def _npm_packages(self) -> list[list[str]]:
        """The package names of each Publish phase, without packing anything."""
        self._method_not_available("_npm_packages")

    def _npm_publish_phases(self, version: str) -> list[list[Path]]:
        _ = version
        self._method_not_available("_npm_publish_phases")

    def _npm_rehearse(self, registry_url: str, version: str) -> None:
        _ = registry_url, version
        self._method_not_available("_npm_rehearse")

    def _get_deploy_steps(
        self,
        *,
        version: str | None = None,
        registry: str | None = None,
        token: str | None = None,
        dry_run: bool = False,
        **options: object,
    ) -> Steps[Step]:
        steps = super()._get_deploy_steps(
            version=version, registry=registry, token=token, dry_run=dry_run, **options
        )
        if registry == NPM and version is not None:
            return self._npm_deploy_steps(steps, NPM, version, NPM_ARGS, dry_run=dry_run)
        if registry != VERDACCIO or version is None:
            return steps
        if dry_run:
            # a dry run starts no container, so it rehearses nothing: it prints the publishes
            return self._npm_deploy_steps(
                steps, VERDACCIO, version, ("--registry", VERDACCIO_DRY_RUN_URL), dry_run=True
            )
        publisher = NpmPublisher(registry)
        verdaccio = Verdaccio(self.ctx)
        rehearsal = _Rehearsal()

        def publish(step: str, *, limit: int | None = None) -> PhaseReport:
            report = publisher.publish_phases(
                self.ctx, rehearsal.phases, version, verdaccio.npm_args, limit=limit
            )
            console.info(f"{step}: {report.summary()}", markup=False)
            mark_step("passed", report.summary())
            return report

        def publish_again() -> None:
            report = publish("npm-publish-again")
            if report.uploaded:
                console.error(
                    f"Expected every package on {registry} already, but uploaded "
                    f"{', '.join(report.uploaded)}.",
                    markup=False,
                )
                raise typer.Exit(1)

        def publish_partial() -> None:
            publish("npm-publish-partial", limit=PARTIAL_UPLOADS)

        def publish_all() -> None:
            publish("npm-publish")

        def pack() -> None:
            rehearsal.phases = self._npm_publish_phases(version)

        steps.add(
            {
                "npm-version-check": Step(
                    lambda: refuse_build_metadata(version),
                    help="Refuse a version with + build metadata, which npm drops",
                ),
                "npm-cli-check": Step(
                    lambda: require_npm_cli(self.ctx),
                    after="npm-version-check",
                    help=f"Require npm {MIN_NPM_CLI_TEXT} or later, which trusted publishing needs",
                ),
                "npm-pack": Step(
                    pack, after="npm-cli-check", help="Pack the tarballs of each Publish phase"
                ),
                "verdaccio-start": Step(
                    verdaccio.start,
                    after="npm-pack",
                    help=f"Start Verdaccio from {VERDACCIO_IMAGE.split('@')[0]} at its digest",
                ),
                "npm-publish-partial": Step(
                    publish_partial,
                    after="verdaccio-start",
                    help=f"Upload {PARTIAL_UPLOADS} packages of the first phase: a partial failure",
                ),
                "npm-publish": Step(
                    publish_all,
                    after="npm-publish-partial",
                    help="Upload every phase in order, skipping what the Registry has",
                ),
                "npm-publish-again": Step(
                    publish_again,
                    after="npm-publish",
                    help="Upload every phase again: every package must be skipped",
                ),
                "npm-rehearse": Step(
                    lambda: self._npm_rehearse(verdaccio.url, version),
                    after="npm-publish-again",
                    help="Install from the Registry and run the package",
                ),
            }
        )
        return steps.add_context(
            "verdaccio",
            verdaccio.removed_at_exit,
            help="Removes the Verdaccio container, even after a failed step",
        )

    def _npm_deploy_steps(
        self,
        steps: Steps[Step],
        registry: str,
        version: str,
        npm_args: Sequence[str],
        *,
        dry_run: bool,
    ) -> Steps[Step]:
        publisher = NpmPublisher(registry)
        phases: list[list[Path]] = []

        def check_version() -> None:
            refuse_build_metadata(version)
            # Verdaccio is a Test registry: a pull request rehearses `latest` there
            if registry == NPM:
                refuse_release_on_pull_request(version)

        def pack() -> None:
            phases[:] = self._npm_publish_phases(version)

        def publish() -> None:
            if not (dry_run or self.ctx.dry_run or bake_settings.github_actions):
                console.error(NO_OIDC, markup=False)
                raise typer.Exit(1)
            report = publisher.publish_phases(self.ctx, phases, version, npm_args, dry_run=dry_run)
            console.info(f"npm-publish: {report.summary()}", markup=False)
            mark_step("passed", report.summary())

        return steps.add(
            {
                "npm-version-check": Step(
                    check_version,
                    help="Refuse + build metadata, which npm drops, and latest from a pull request",
                ),
                "npm-cli-check": Step(
                    lambda: require_npm_cli(self.ctx),
                    after="npm-version-check",
                    help=f"Require npm {MIN_NPM_CLI_TEXT} or later, which trusted publishing needs",
                ),
                "npm-pack": Step(
                    pack, after="npm-cli-check", help="Pack the tarballs of each Publish phase"
                ),
                "npm-publish": Step(
                    publish,
                    after="npm-pack",
                    help="Upload every phase in order by trusted publishing, skipping what npm has",
                ),
            }
        )

    def _get_check_deploy_steps(
        self, version: str, *, registry: str | None = None, **options: object
    ) -> Steps[Step]:
        steps = super()._get_check_deploy_steps(version, registry=registry, **options)
        if registry != NPM:
            return steps
        return steps.add(
            {
                "registry-has-version": Step(
                    lambda: self._check_npm_has_version(version),
                    help="Check that npm has every package of every Publish phase at the version",
                )
            }
        )

    def _check_npm_has_version(self, version: str) -> None:
        if self.ctx.dry_run:
            console.echo(f"Would check npm for every package at {version}", highlight=False)
            return
        names = [name for phase in self._npm_packages() for name in phase]
        unresolved = dict.fromkeys(names, MISSING)
        for delay in (*CHECK_RETRY_DELAYS, None):
            unresolved = {
                name: state
                for name in unresolved
                if (state := _npm_lookup(name, version)) != PRESENT
            }
            if not unresolved or delay is None:
                break
            console.echo(
                f"Retrying in {delay}s: {len(unresolved)} of {len(names)} not confirmed",
                highlight=False,
            )
            time.sleep(delay)
        for name in names:
            label, _, error = unresolved.get(name, PRESENT).partition(": ")
            detail = f": {error}" if error else ""
            console.echo(f"{label} {name}@{version}{detail}", highlight=False)
        if unresolved:
            console.error(
                f"{len(unresolved)} of {len(names)} packages are unconfirmed on npm at {version}.",
                markup=False,
            )
            raise typer.Exit(1)


def _npm_lookup(name: str, version: str) -> str:
    try:
        return MISSING if lookup_release(NPM, name, version) is None else PRESENT
    except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
        # a 5xx or a dropped connection says nothing about the package: ask again
        return f"{LOOKUP_FAILED}: {error}"


__all__ = ["NPM", "VERDACCIO", "NodeLibSpace"]
