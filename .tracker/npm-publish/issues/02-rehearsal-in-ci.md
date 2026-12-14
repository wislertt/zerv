# 02: Run the Rehearsal in CI on every PR and release

Status: ready-for-agent

**What to build:** Every CI run and every CD run gets a `deploy-verdaccio` job that runs ticket 01's Rehearsal. The job gets npm 11.5.1 or later from mise, not from the runner image. The workflows are regenerated, not hand-edited.

**Blocked by:** 01

- [x] `bake lint` passes on the regenerated workflows.
- [ ] Ask the owner, then push `feat/npm-publish` and open the draft integration PR to `main` (spec, "Landing model").
- [ ] Live check on that PR's run:
    - `deploy-verdaccio` is green,
    - its log shows the ticket 01 sequence,
    - `npm --version` is 11.5.1 or later,
    - the step reports `zerv <PR version>`.
- [ ] Negative check: a throwaway commit that breaks `optionalDependencies` turns `deploy-verdaccio` red. Drop that commit afterwards.
- [ ] Perf: record the job's duration next to ticket 01's local number, and explain any gap over 2 minutes.

## Comments

### 2026-12-14: implemented on `ticket/02-rehearsal-in-ci`, not pushed

**Jobs.** `WheelMixin._get_deploy_jobs` adds `DeployJob("ci", "verdaccio")` and `DeployJob("cd", "verdaccio")`; `uv run bake mc sync` regenerated `ci.yml`, `cd.yml` and `bake.lock`. In both workflows `deploy-verdaccio` has `needs: [build, zerv-versioning]`, no `if:` (every run), `permissions: contents: read`, `VERSION` set to the semver output of `zerv-versioning`, downloads `dist-*` by target into `artifacts/`, and runs `bake deploy --registry "$REGISTRY" --version "$VERSION"`. Nothing else needs it yet: the CD real uploads don't wait for it until ticket 05 adds `deploy-npm` with `after=("verdaccio",)`.

**npm from mise.** `.mise.toml` gets `node = "latest"` (bakelib's `BaseNodeSpace` already lists `node` in its mise tools, the file just lacked it), so `jdx/mise-action` installs node and its npm in the job. A new first-phase step `npm-cli-check` runs `npm --version`, prints `npm X (>= 11.5.1)` and fails before packing on anything older. It also runs in a dry run, as it only reads. Locally: node 26.15.0, npm 11.21.3.

**Tests.**

- Seam 1 (`tests/unit/scripts/mixins/test_npm_publish.py`): an npm older than 11.5.1 (11.5.0, 10.9.2, 9.99.99) fails before any pack or container, 11.5.1 and later publish all 9, a dry run prints the npm version and uploads nothing, and `--plan` lists `npm-cli-check` after `npm-version-check`.
- Seam 2 (`tests/unit/test_deploy_workflows.py`): reads the committed `ci.yml` and `cd.yml` (bake lint's `managed-content-drift` keeps them equal to what `bake mc` renders) and checks `deploy-verdaccio`'s needs, missing `if:`, read-only permissions, version env, by-target download and deploy command. Tickets 04 and 05 add their `deploy-npm` checks here.

**Waiting for the push.** The push/draft PR, the live run, the negative check and the CI perf boxes stay open: the owner hasn't approved the push yet.
