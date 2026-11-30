"""Temporary adapter. Does NOT move to bakefile: delete it after the release.

It only makes bakelib's Space read the template copies in bakelib_next/managed/
and bakelib_next/zerv_flow_jobs/. Those files are what moves upstream (see
bakelib_next/__init__.py).
"""

from importlib.resources import files

import bakelib
from bakelib.managed_content import ManagedFile
from bakelib.spaces.github_actions.zerv_flow import (
    SECTIONS_HOOK,
    WORKFLOW_PATHS,
    _render_sections,
    read_zerv_flow_jobs,
)

PACKAGE = "bakelib_next"
ZERV_CD_VERSIONING = read_zerv_flow_jobs(files(PACKAGE) / "zerv_flow_jobs" / "cd-versioning.yml")


class ZervFlowGitHubActionsSpace(bakelib.ZervFlowGitHubActionsSpace):
    def _get_managed_files(self) -> dict[str, ManagedFile]:
        managed_files = super()._get_managed_files()
        flow_jobs = self._flow().jobs
        # same as upstream, with ci.yml and cd.yml read from bakelib_next/managed/
        for name, path in WORKFLOW_PATHS.items():
            managed_file = ManagedFile(PACKAGE, f"{name}.yml")
            if sections := _render_sections(name, getattr(flow_jobs, name)):
                managed_file = managed_file.insert(SECTIONS_HOOK, sections)
            managed_files[path] = managed_file
        return managed_files
