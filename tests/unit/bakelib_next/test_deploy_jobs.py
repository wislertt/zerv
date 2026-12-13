import re
import textwrap
from typing import Any

import pytest
import yaml
from bakelib.managed_content import ManagedContentError
from bakelib.spaces.base.steps import DeployWorkflow

from bakelib_next.deploy_jobs import DeployJob, deploy_jobs, deploy_workflow
from bakelib_next.github_release import GITHUB_RELEASE_JOB
from bakelib_next.space import REGISTRY_JOBS

REGISTRIES = {**REGISTRY_JOBS, "github-release": GITHUB_RELEASE_JOB}

CI_DECLARED = {"check-pre-release", "zerv-versioning"}
CD_DECLARED = {"semantic-release", "zerv-versioning"}
INSTALL = ["uv sync --frozen"]
BUILD_VERSION = "${{ fromJson(needs.zerv-versioning.outputs.versions).pep440 }}"
SEMVER = "${{ fromJson(needs.zerv-versioning.outputs.versions).semver }}"
HAS_LABEL = "${{ needs.check-pre-release.outputs.has_label == 'true' }}"
TEMPLATE_TAG = re.compile(r"\{%[^%]*%\}")
EDITABLE_BLOCK = re.compile(r"\{% editable (\w+) %\}")
CD_ALL = [
    DeployJob("cd", "test-pypi"),
    DeployJob("cd", "pypi"),
    DeployJob("cd", "github-release"),
    DeployJob("cd", "crates", after=("github-release",)),
]


def _texts(
    workflow: DeployWorkflow, deploys: list[DeployJob], **options: Any
) -> list[tuple[str, str]]:
    declared = CI_DECLARED if workflow == "ci" else CD_DECLARED
    return deploy_jobs(workflow, deploys, REGISTRIES, declared, INSTALL, **options)


def _render(workflow: DeployWorkflow, deploys: list[DeployJob], **options: Any) -> dict[str, Any]:
    jobs = _texts(workflow, deploys, **options)
    # one document, so a job's `*deploy-steps` resolves to the anchor of an earlier one
    text = "".join(f"    {name}:\n{textwrap.indent(body, ' ' * 8)}" for name, body in jobs)
    return yaml.safe_load("jobs:\n" + TEMPLATE_TAG.sub("", text))["jobs"]


def _workflow(registry: str) -> dict[Any, Any]:
    text = deploy_workflow(registry, REGISTRIES[registry], INSTALL).read_template()
    return yaml.safe_load(TEMPLATE_TAG.sub("", text))


def _step(job: dict[str, Any], name: str) -> dict[str, Any]:
    return next(step for step in job["steps"] if step["name"] == name)


class TestPyPI:
    def test_cd_builds_once_then_uploads_each_registry_by_trusted_publishing(self) -> None:
        jobs = _render("cd", [DeployJob("cd", "test-pypi"), DeployJob("cd", "pypi")])

        assert list(jobs) == ["build", "deploy-test-pypi", "deploy-pypi"]
        assert jobs["build"] == {
            "needs": "zerv-versioning",
            "uses": "$/.github/workflows/build.yml",
            "with": {"version": BUILD_VERSION},
        }
        for registry in ("test-pypi", "pypi"):
            job = jobs[f"deploy-{registry}"]
            assert job["needs"] == "build"
            assert job["permissions"] == {"contents": "read", "id-token": "write"}
            assert job["env"] == {"REGISTRY": registry}
            assert _step(job, "download-dist")["with"] == {
                "pattern": "dist-*",
                "path": "dist/",
                "merge-multiple": True,
            }
            assert _step(job, "deploy") == {
                "name": "deploy",
                "run": 'bake deploy --registry "$REGISTRY"',
            }

    def test_jobs_with_the_same_steps_write_them_once(self) -> None:
        deploys = [DeployJob("cd", "test-pypi"), DeployJob("cd", "pypi")]
        text = dict(_texts("cd", deploys))

        assert "steps: &deploy-steps\n" in text["deploy-test-pypi"]
        assert text["deploy-pypi"].endswith("steps: *deploy-steps\n")


class TestWhen:
    def test_label_gates_the_deploy_and_a_build_only_it_uses(self) -> None:
        jobs = _render("ci", [DeployJob("ci", "test-pypi", when="pre-release-label")])

        assert jobs["build"]["needs"] == ["zerv-versioning", "check-pre-release"]
        assert jobs["build"]["if"] == HAS_LABEL
        assert jobs["deploy-test-pypi"]["needs"] == ["build", "check-pre-release"]
        assert jobs["deploy-test-pypi"]["if"] == HAS_LABEL

    def test_an_ungated_deploy_keeps_the_build_ungated(self) -> None:
        jobs = _render(
            "ci",
            [DeployJob("ci", "test-pypi", when="pre-release-label"), DeployJob("ci", "pypi")],
        )

        assert jobs["build"]["needs"] == "zerv-versioning"
        assert "if" not in jobs["build"]

    @pytest.mark.parametrize(
        ("workflow", "when"),
        [("cd", "pre-release-label"), ("ci", "on-tuesdays")],
    )
    def test_rejects_a_when_ci_cannot_read(self, workflow: DeployWorkflow, when: Any) -> None:
        with pytest.raises(ManagedContentError, match="when"):
            _texts(workflow, [DeployJob(workflow, "pypi", when=when)])


class TestAllowFail:
    def test_a_failed_upload_does_not_fail_the_workflow(self) -> None:
        jobs = _render("cd", [DeployJob("cd", "pypi", allow_fail=True)])

        assert jobs["deploy-pypi"]["continue-on-error"] is True


class TestRejects:
    def test_a_registry_with_no_registry_job(self) -> None:
        with pytest.raises(ManagedContentError, match="'npm' has no RegistryJob"):
            deploy_jobs("cd", [DeployJob("cd", "npm")], REGISTRY_JOBS, CD_DECLARED, INSTALL)

    def test_a_registry_twice_in_one_workflow(self) -> None:
        deploys = [DeployJob("cd", "pypi"), DeployJob("cd", "pypi")]

        with pytest.raises(ManagedContentError, match="twice"):
            deploy_jobs("cd", deploys, REGISTRY_JOBS, CD_DECLARED, INSTALL)

    def test_a_build_with_no_versioning_job(self) -> None:
        with pytest.raises(ManagedContentError, match="zerv-versioning"):
            deploy_jobs("cd", [DeployJob("cd", "pypi")], REGISTRY_JOBS, set(), INSTALL)


class TestCrates:
    def test_calls_its_workflow_with_the_semver_version_and_the_publish_grant(self) -> None:
        jobs = _render("cd", [DeployJob("cd", "crates")])

        assert jobs == {
            "deploy-crates": {
                "name": "deploy-crates",
                "needs": "zerv-versioning",
                "permissions": {"contents": "read", "id-token": "write"},
                "uses": "$/.github/workflows/deploy-crates.yml",
                "with": {"version": SEMVER},
            }
        }

    def test_a_dry_run_calls_it_with_dry_run_and_no_write_grant(self) -> None:
        deploy = DeployJob("ci", "crates", when="pre-release-label", dry_run=True)

        job = _render("ci", [deploy])["deploy-crates"]

        assert job["needs"] == ["zerv-versioning", "check-pre-release"]
        assert job["if"] == HAS_LABEL
        assert job["permissions"] == {"contents": "read"}
        assert job["with"] == {"version": SEMVER, "dry_run": True}

    def test_its_workflow_uploads_with_a_token_from_crates_io_auth(self) -> None:
        workflow = _workflow("crates")

        assert workflow[True]["workflow_call"]["inputs"]["dry_run"]["type"] == "boolean"
        job = workflow["jobs"]["deploy-crates"]
        assert "permissions" not in job
        assert job["env"] == {
            "REGISTRY": "crates",
            "VERSION": "${{ inputs.version }}",
            "DRY_RUN": "${{ inputs.dry_run && '--dry-run' || '' }}",
        }
        assert [step["name"] for step in job["steps"]] == [
            "checkout",
            "setup-mise",
            "install-dependencies",
            "setup-path",
            "crates-io-auth",
            "deploy",
        ]
        assert _step(job, "crates-io-auth")["if"] == "${{ !inputs.dry_run }}"
        assert _step(job, "deploy") == {
            "name": "deploy",
            "env": {"BAKE_PUBLISH_TOKEN": "${{ steps.crates-io-auth.outputs.token }}"},
            "run": 'bake deploy --registry "$REGISTRY" --version "$VERSION" ${DRY_RUN:+"$DRY_RUN"}',
        }

    def test_rejects_allow_fail_on_a_reusable_registry(self) -> None:
        with pytest.raises(ManagedContentError, match="continue-on-error"):
            _texts("cd", [DeployJob("cd", "crates", allow_fail=True)])


class TestGitHubRelease:
    def test_uploads_each_targets_artifact_with_the_job_token(self) -> None:
        job = _render("cd", [DeployJob("cd", "github-release")])["deploy-github-release"]

        assert job["needs"] == ["build", "zerv-versioning"]
        assert job["permissions"] == {"contents": "write"}
        assert job["env"] == {"REGISTRY": "github-release", "VERSION": SEMVER}
        assert _step(job, "download-dist")["with"] == {"pattern": "dist-*", "path": "artifacts/"}
        assert _step(job, "deploy") == {
            "name": "deploy",
            "env": {"GH_TOKEN": "${{ github.token }}"},
            "run": 'bake deploy --registry "$REGISTRY" --version "$VERSION"',
        }

    def test_a_dry_run_gets_no_write_grant(self) -> None:
        deploy = DeployJob("cd", "github-release", dry_run=True)

        job = _render("cd", [deploy])["deploy-github-release"]

        assert job["permissions"] == {"contents": "read"}


class TestAfter:
    def test_waits_for_the_named_deploy(self) -> None:
        jobs = _render("cd", CD_ALL)

        assert jobs["deploy-crates"]["needs"] == ["zerv-versioning", "deploy-github-release"]

    @pytest.mark.parametrize(
        "deploys",
        [
            [
                DeployJob("cd", "crates", after=("github-release",)),
                DeployJob("cd", "github-release"),
            ],
            [DeployJob("cd", "crates", after=("crates",))],
            [DeployJob("cd", "crates", after=("npm",))],
        ],
    )
    def test_rejects_a_deploy_not_listed_before_it(self, deploys: list[DeployJob]) -> None:
        with pytest.raises(ManagedContentError, match="after names"):
            _texts("cd", deploys)


class TestSharedJobText:
    def test_no_deploy_job_restores_a_cache(self) -> None:
        jobs = _render("cd", CD_ALL)

        crates = _workflow("crates")["jobs"]["deploy-crates"]
        for job in (
            *(jobs[f"deploy-{r}"] for r in ("test-pypi", "pypi", "github-release")),
            crates,
        ):
            assert _step(job, "setup-mise")["with"] == {"cache": False}

    def test_every_editable_block_has_its_own_name(self) -> None:
        text = "".join(body for _, body in _texts("cd", CD_ALL))

        names = EDITABLE_BLOCK.findall(text)
        assert len(names) == len(set(names))

    def test_only_jobs_with_the_same_steps_share_them(self) -> None:
        jobs = _render("cd", CD_ALL)

        assert jobs["deploy-pypi"]["steps"] == jobs["deploy-test-pypi"]["steps"]
        assert jobs["deploy-github-release"]["steps"] != jobs["deploy-pypi"]["steps"]


class TestCiBuild:
    def test_always_builds_every_pull_request_while_deploys_wait_for_the_label(self) -> None:
        jobs = _render(
            "ci", [DeployJob("ci", "test-pypi", when="pre-release-label")], ci_build="always"
        )

        assert jobs["build"] == {
            "needs": "zerv-versioning",
            "uses": "$/.github/workflows/build.yml",
            "with": {"version": BUILD_VERSION},
        }
        assert jobs["deploy-test-pypi"]["if"] == HAS_LABEL

    def test_always_builds_with_no_deploy_in_ci(self) -> None:
        assert list(_render("ci", [], ci_build="always")) == ["build"]
