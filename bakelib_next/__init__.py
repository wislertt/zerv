"""Staging area for bakelib changes, used by bakefile.py until they ship upstream.

What moves to bakefile (wislertt/bakefile) is template text only. Copy each file
over bakelib's file of the same path:
- managed/ci.yml, managed/cd.yml -> bakelib/spaces/github_actions/managed/
  The `concurrency` block is editable. zerv's ci must not cancel in-progress
  runs: that strands the seeded sandbox locks of the lock tests.
- zerv_flow_jobs/cd-versioning.yml -> bakelib/spaces/github_actions/zerv_flow_jobs/
  create-version-prefix-tags runs only when semantic-release published a release.

What does NOT move to bakefile: zerv_flow.py, including its
ZervFlowGitHubActionsSpace subclass. It is a temporary adapter that makes
bakelib's Space read the template copies above, because bakelib hardcodes its
own package as the template source. It holds no upstream logic, so it is
deleted, not upstreamed.

Clean up after the bakefile release that ships the files above:
1. Bump the bakefile dev dependency in pyproject.toml to that release and run
   `uv lock`.
2. bakefile.py: import ZervFlowGitHubActionsSpace and ZERV_CD_VERSIONING from
   bakelib instead of bakelib_next. The `$/` rewrite (`_call_self_repo`) stays:
   it is zerv-only.
3. Delete this package and drop "bakelib_next" from `[tool.deptry]
   extend_exclude` in pyproject.toml.
4. Drop the `bakelib_next/managed/` exclusions from the editable blocks in
   oxfmt.config.ts (`ignorePatterns`) and .pre-commit-config.yaml (check-yaml).
5. Run `bake mc sync`. If upstream named the editable block other than
   `concurrency`, the stored ci.yml value (`cancel-in-progress: false` and its
   comment) is lost, so set it again. The `git diff` of ci.yml and cd.yml should
   show nothing but template changes from the release.
6. Run `bake lint`, and check a CI run on the PR still calls `$/...` workflows.
"""

from bakelib_next.zerv_flow import ZERV_CD_VERSIONING, ZervFlowGitHubActionsSpace

__all__ = ["ZERV_CD_VERSIONING", "ZervFlowGitHubActionsSpace"]
