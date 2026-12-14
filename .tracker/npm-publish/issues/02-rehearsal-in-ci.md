# 02: Run the Rehearsal in CI on every PR and release

Status: resolved

**What to build:** Every CI run and every CD run gets a `deploy-verdaccio` job that runs ticket 01's Rehearsal. The job gets npm 11.5.1 or later from mise, not from the runner image. The workflows are regenerated, not hand-edited.

**Blocked by:** 01

- [x] `bake lint` passes on the regenerated workflows.
- [x] Ask the owner, then push `feat/npm-publish` and open the draft integration PR to `main` (spec, "Landing model").
- [x] Live check on that PR's run:
    - `deploy-verdaccio` is green,
    - its log shows the ticket 01 sequence,
    - `npm --version` is 11.5.1 or later,
    - the step reports `zerv <PR version>`.
- [x] Negative check: a throwaway commit that breaks `optionalDependencies` turns `deploy-verdaccio` red. Drop that commit afterwards.
- [x] Perf: record the job's duration next to ticket 01's local number, and explain any gap over 2 minutes.

## Comments

### 2026-12-14: implemented on `ticket/02-rehearsal-in-ci`, not pushed

**Jobs.** `WheelMixin._get_deploy_jobs` adds `DeployJob("ci", "verdaccio")` and `DeployJob("cd", "verdaccio")`; `uv run bake mc sync` regenerated `ci.yml`, `cd.yml` and `bake.lock`. In both workflows `deploy-verdaccio` has `needs: [build, zerv-versioning]`, no `if:` (every run), `permissions: contents: read`, `VERSION` set to the semver output of `zerv-versioning`, downloads `dist-*` by target into `artifacts/`, and runs `bake deploy --registry "$REGISTRY" --version "$VERSION"`. Nothing else needs it yet: the CD real uploads don't wait for it until ticket 05 adds `deploy-npm` with `after=("verdaccio",)`.

**npm from mise.** `.mise.toml` gets `node = "latest"` (bakelib's `BaseNodeSpace` already lists `node` in its mise tools, the file just lacked it), so `jdx/mise-action` installs node and its npm in the job. A new first-phase step `npm-cli-check` runs `npm --version`, prints `npm X (>= 11.5.1)` and fails before packing on anything older. It also runs in a dry run, as it only reads. Locally: node 26.15.0, npm 11.21.3.

**Tests.**

- Seam 1 (`tests/unit/scripts/mixins/test_npm_publish.py`): an npm older than 11.5.1 (11.5.0, 10.9.2, 9.99.99) fails before any pack or container, 11.5.1 and later publish all 9, a dry run prints the npm version and uploads nothing, and `--plan` lists `npm-cli-check` after `npm-version-check`.
- Seam 2 (`tests/unit/test_deploy_workflows.py`): reads the committed `ci.yml` and `cd.yml` (bake lint's `managed-content-drift` keeps them equal to what `bake mc` renders) and checks `deploy-verdaccio`'s needs, missing `if:`, read-only permissions, version env, by-target download and deploy command. Tickets 04 and 05 add their `deploy-npm` checks here.

**Waiting for the push.** The push/draft PR, the live run, the negative check and the CI perf boxes stay open: the owner hasn't approved the push yet.

### 2026-12-14: live check on the integration PR

The owner approved the push. `feat/npm-publish` was pushed and draft PR [wislertt/zerv#350](https://github.com/wislertt/zerv/pull/350) opened.

The first run (49216339319, at b79ce0d) failed every Linux and Windows Python leg on `test_refuses_to_upload_outside_github_actions`: the runner sets `GITHUB_ACTIONS`, so the refusal never fired. 45045c2 pins the flag to false in that test.

CI run [49218404752](https://github.com/wislertt/zerv/actions/runs/49218404752) at 6fdb77a is green. In job `deploy-verdaccio` (151417100064):

- `npm 11.21.3 (>= 11.5.1)`
- `npm-publish-partial: 3 uploaded, 0 skipped`, then `npm-publish: 6 uploaded, 3 skipped`, then `npm-publish-again: 0 uploaded, 9 skipped`, every upload `under next`
- `zerv --version: zerv 0.8.58-alpha.14571.post.23`, the PR's `VERSION`, so CI builds at the deploy version (the mismatch from ticket 01's local run doesn't occur here)
- `docker rm --force bake-verdaccio-20828cbf` ran

Perf: the job took 1m47s (05:25:56 to 05:27:43), against 34 s locally on a warm image. The gap is 73 s, under 2 minutes: checkout, mise setup and the artifact download, before the Rehearsal itself (05:27:06 to 05:27:40, 34 s).

The negative check is still open.

### 2026-12-14: negative check

74f2eca pinned every `optionalDependencies` entry to `<version>-broken`. CI run [49224921400](https://github.com/wislertt/zerv/actions/runs/49224921400) failed. In job `deploy-verdaccio` (151437527096) the publish phases still passed (3, then 6 plus 3 skipped, then 9 skipped), `npm install zerv-version@0.8.58-alpha.14571.post.37` added only the Main package, and `npx --no-install zerv --version` exited 1 with `BinaryNotFound: No zerv binary found for linux-x64: install @wisl/zerv-linux-x64`. `npm-rehearse` failed, `docker rm --force` still ran, and the job exited 1. The JS unit tests in `nodejs/tests/platform-packages.test.ts` failed on the same pin. The PR is past its first push, so the commit was not dropped: ba0be1e reverts it as a new commit.
