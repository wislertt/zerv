from pathlib import Path
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]


def _jobs(workflow: str) -> dict[str, Any]:
    text = (ROOT / ".github" / "workflows" / f"{workflow}.yml").read_text()
    return yaml.safe_load(text)["jobs"]


@pytest.mark.parametrize("workflow", ["ci", "cd"])
class TestLocalNpmDeployJob:
    def test_runs_on_every_run_with_the_build_and_its_version(self, workflow: str) -> None:
        job = _jobs(workflow)["deploy-local-npm"]

        assert "if" not in job
        assert job["needs"] == ["build", "zerv-versioning"]
        assert job["env"]["REGISTRY"] == "local-npm"
        assert (
            job["env"]["VERSION"]
            == "${{ fromJson(needs.zerv-versioning.outputs.versions).semver }}"
        )

    def test_reads_only_the_repository(self, workflow: str) -> None:
        assert _jobs(workflow)["deploy-local-npm"]["permissions"] == {"contents": "read"}

    def test_deploys_the_per_target_artifacts_at_the_version(self, workflow: str) -> None:
        steps = {step["name"]: step for step in _jobs(workflow)["deploy-local-npm"]["steps"]}

        assert "merge-multiple" not in steps["download-dist"]["with"]
        assert steps["deploy"]["run"] == 'bake deploy --registry "$REGISTRY" --version "$VERSION"'


@pytest.mark.parametrize("workflow", ["ci", "cd"])
class TestNpmDeployJob:
    def test_calls_the_shared_npm_upload_at_the_semver_version(self, workflow: str) -> None:
        job = _jobs(workflow)["deploy-npm"]

        assert job["uses"].endswith("/.github/workflows/deploy-npm.yml")
        assert job["with"]["version"] == (
            "${{ fromJson(needs.zerv-versioning.outputs.versions).semver }}"
        )

    def test_does_not_wait_for_the_rehearsal(self, workflow: str) -> None:
        needs = _jobs(workflow)["deploy-npm"]["needs"]

        assert "build" in needs
        assert "deploy-local-npm" not in needs

    def test_grants_trusted_publishing_and_only_reads_the_repository(self, workflow: str) -> None:
        assert _jobs(workflow)["deploy-npm"]["permissions"] == {
            "contents": "read",
            "id-token": "write",
        }

    def test_runs_only_on_pre_release_labelled_prs_in_ci(self, workflow: str) -> None:
        job = _jobs(workflow)["deploy-npm"]

        if workflow == "ci":
            assert "check-pre-release" in job["needs"]
            assert job["if"] == "${{ needs.check-pre-release.outputs.has_label == 'true' }}"
        else:
            assert "if" not in job


class TestSharedNpmUpload:
    def test_deploys_the_per_target_artifacts_to_npm_at_the_version(self) -> None:
        job = _jobs("deploy-npm")["deploy-npm"]
        steps = {step["name"]: step for step in job["steps"]}

        assert job["env"]["REGISTRY"] == "npm"
        assert job["env"]["VERSION"] == "${{ inputs.version }}"
        assert "merge-multiple" not in steps["download-dist"]["with"]
        assert steps["deploy"]["run"].startswith(
            'bake deploy --registry "$REGISTRY" --version "$VERSION"'
        )
