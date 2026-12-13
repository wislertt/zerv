from pathlib import Path

import pytest
from bake import context
from bakelib import DeployJob as BakelibDeployJob
from bakelib.spaces.github_actions import ZERV_FLOW_PYTHON_LIB

from bakelib_next import DeployJob, GitHubReleaseSpace, ZervFlowGitHubActionsSpace


class _Bakebook(GitHubReleaseSpace, ZervFlowGitHubActionsSpace):
    bake_manage_content = True
    zerv_flow = ZERV_FLOW_PYTHON_LIB

    def _get_deploy_jobs(self) -> list[DeployJob | BakelibDeployJob]:  # ty: ignore[incompatible-method-override]
        return [
            BakelibDeployJob("cd", "pypi"),
            DeployJob("cd", "github-release"),
            DeployJob("cd", "crates", after=("github-release",)),
        ]


class _AlwaysBuilds(_Bakebook):
    ci_build = "always"


def _deploy_section(bakebook: _Bakebook, workflow: str) -> dict[str, str]:
    jobs = getattr(bakebook._get_zerv_flow_jobs(), workflow).deploy_without_env.jobs
    return {job.name: job.text for job in jobs}


class TestZervFlowGitHubActionsSpace:
    def test_deploys_to_registries_of_every_space(self, tmp_path: Path) -> None:
        with context(chdir=tmp_path):
            jobs = _deploy_section(_Bakebook(), "cd")

        assert list(jobs) == ["build", "deploy-pypi", "deploy-github-release", "deploy-crates"]

    @pytest.mark.parametrize(("bakebook", "ci"), [(_Bakebook, []), (_AlwaysBuilds, ["build"])])
    def test_ci_builds_with_no_deploy_only_when_asked(
        self, tmp_path: Path, bakebook: type[_Bakebook], ci: list[str]
    ) -> None:
        with context(chdir=tmp_path):
            jobs = _deploy_section(bakebook(), "ci")

        assert list(jobs) == ci
        assert all("if:" not in text for text in jobs.values())

    def test_manages_the_workflow_of_a_reusable_registry(self, tmp_path: Path) -> None:
        with context(chdir=tmp_path):
            workflows = _Bakebook()._get_zerv_flow_jobs().workflows

        assert ".github/workflows/deploy-crates.yml" in workflows
        assert ".github/workflows/deploy-github-release.yml" not in workflows
