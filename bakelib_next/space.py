from typing import ClassVar

from bakelib import ZervFlowGitHubActionsSpace as _ZervFlowGitHubActionsSpace
from bakelib.spaces.base import BaseSpace
from bakelib.spaces.github_actions import ZervFlowJobs

from .deploy_jobs import CiBuild, DeployJob, Permission, RegistryJob, add_deploy_jobs

TRUSTED_PUBLISHING = {"id-token": Permission("write", "upload by trusted publishing")}
CRATES_AUTH = """\
- name: crates-io-auth
  id: crates-io-auth
  uses: rust-lang/crates-io-auth-action@3268eb413133e2960fa4ae0e963ca76380c54cd9 # v1.0.6

"""
REGISTRY_JOBS = {
    "pypi": RegistryJob(TRUSTED_PUBLISHING),
    "test-pypi": RegistryJob(TRUSTED_PUBLISHING),
    "crates": RegistryJob(
        TRUSTED_PUBLISHING,
        dist=None,
        version="semver",
        auth=CRATES_AUTH,
        token="${{ steps.crates-io-auth.outputs.token }}",
        reusable=True,
    ),
}


class DeployJobsSpace(BaseSpace):
    def _get_registry_jobs(self) -> dict[str, RegistryJob]:
        return {}


class ZervFlowGitHubActionsSpace(_ZervFlowGitHubActionsSpace, DeployJobsSpace):
    ci_build: ClassVar[CiBuild] = "with-deploys"

    def _get_registry_jobs(self) -> dict[str, RegistryJob]:
        return {**super()._get_registry_jobs(), **REGISTRY_JOBS}

    def _add_deploy_jobs(self, jobs: ZervFlowJobs) -> None:
        # bakelib's DeployJob is this one without its last fields
        deploys = [DeployJob(*deploy) for deploy in self._get_deploy_jobs()]
        add_deploy_jobs(
            jobs,
            deploys,
            self._get_registry_jobs(),
            self._get_ci_install_commands(),
            self.ci_build,
        )
