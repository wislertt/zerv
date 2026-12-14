from pathlib import Path
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]


def _jobs(workflow: str) -> dict[str, Any]:
    text = (ROOT / ".github" / "workflows" / f"{workflow}.yml").read_text()
    return yaml.safe_load(text)["jobs"]


@pytest.mark.parametrize("workflow", ["ci", "cd"])
class TestVerdaccioRehearsal:
    def test_runs_on_every_run_with_the_build_and_its_version(self, workflow: str) -> None:
        job = _jobs(workflow)["deploy-verdaccio"]

        assert "if" not in job
        assert job["needs"] == ["build", "zerv-versioning"]
        assert job["env"]["REGISTRY"] == "verdaccio"
        assert (
            job["env"]["VERSION"]
            == "${{ fromJson(needs.zerv-versioning.outputs.versions).semver }}"
        )

    def test_reads_only_the_repository(self, workflow: str) -> None:
        assert _jobs(workflow)["deploy-verdaccio"]["permissions"] == {"contents": "read"}

    def test_deploys_the_per_target_artifacts_at_the_version(self, workflow: str) -> None:
        steps = {step["name"]: step for step in _jobs(workflow)["deploy-verdaccio"]["steps"]}

        assert "merge-multiple" not in steps["download-dist"]["with"]
        assert steps["deploy"]["run"] == 'bake deploy --registry "$REGISTRY" --version "$VERSION"'
