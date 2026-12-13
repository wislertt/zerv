from pathlib import Path

import typer
from bake import Step, Steps, console
from bakelib import BaseLibSpace

from .deploy_jobs import ARTIFACTS_DIR, Permission, RegistryJob
from .space import DeployJobsSpace

GITHUB_RELEASE = "github-release"
GITHUB_RELEASE_JOB = RegistryJob(
    {"contents": Permission("write", "upload the release assets")},
    dist="by-target",
    version="semver",
    env={"GH_TOKEN": "${{ github.token }}"},
)


class GitHubReleaseSpace(BaseLibSpace, DeployJobsSpace):
    def get_publish_registries(self) -> set[str]:
        return super().get_publish_registries() | {GITHUB_RELEASE}

    def _resolve_registry(self, registry: str | None) -> str:
        # gh uploads the assets itself, so the registry has no Publisher to look up
        if registry == GITHUB_RELEASE:
            return registry
        return super()._resolve_registry(registry)

    def _get_registry_jobs(self) -> dict[str, RegistryJob]:
        return {**super()._get_registry_jobs(), GITHUB_RELEASE: GITHUB_RELEASE_JOB}

    def _get_release_assets(self, artifacts_dir: Path) -> list[Path]:
        return sorted(path for path in artifacts_dir.rglob("*") if path.is_file())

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
        if registry != GITHUB_RELEASE:
            return steps
        return steps.add(
            {
                "gh-release-upload": Step(
                    lambda: self._upload_release(version, dry_run=dry_run),
                    help="Upload the release assets to the GitHub release v<version>",
                )
            }
        )

    def _upload_release(self, version: str | None, *, dry_run: bool) -> None:
        tag = f"v{self._determine_new_version(version)}"
        assets = [path.as_posix() for path in self._get_release_assets(Path(ARTIFACTS_DIR))]
        if not (assets or self.ctx.dry_run):
            console.error(f"No release assets for {tag} from {ARTIFACTS_DIR}/.", markup=False)
            raise typer.Exit(1)
        # --dry-run only prints the gh calls; None leaves bake's own -n in charge
        printed = True if dry_run else None
        view = self.ctx.run(
            ["gh", "release", "view", tag], check=False, capture_output=True, dry_run=printed
        )
        if view.returncode != 0:
            self.ctx.run(
                ["gh", "release", "create", tag, "--verify-tag", "--title", tag, "--notes", ""]
            )
        self.ctx.run(["gh", "release", "upload", tag, *assets, "--clobber"], dry_run=printed)
