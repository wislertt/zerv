# Plan: publish zerv to npm

Status: needs-triage (plan only; execution starts on the owner's go)

Goal: get zerv publishing to npm from the zerv repo, iterating until a real npm release succeeds. Done when the npm acceptance criteria of `.tracker/backlog/npm-publish.md` hold: all 9 packages on npm at the tag version with `zerv-version` last, the Verdaccio rehearsal gates the real upload, a re-run after a partial failure succeeds, and the `bakelib_next` checklist in the backlog is complete.

Ask the owner before every push, PR, npmjs.com publish, trusted-publisher setup, and before adding repo labels or environments. Verdaccio is free to use.

## What changes from the brief

Checked against the code on `main` at `72c37c6` (bakefile 0.0.111) and against a prototype run on 2026-12-14.

1. **No binary wiring is needed.** `build-bin.yml` is gone. Each `build` leg uploads its wheel as the artifact `dist-<target>`, and `scripts/mixins/wheel.py:_extract_release_binaries` already turns `artifacts/dist-*` into the 8 `zerv-<target>[.exe]` files for the GitHub release. The npm deploy jobs use `dist="by-target"` and call the same function. The 8 `BUILD_TARGETS` are the 8 `PLATFORM_TARGETS`.
2. **(b) The Verdaccio service container is not needed.** In the prototype, the deploy step started Verdaccio itself with `docker run`, so the generated deploy-job text works unchanged, and `bake deploy --registry verdaccio` is one command both locally and in CI. bakelib's `DEPLOY_HEAD` has no `services:` key, and this approach doesn't need one. Record it in the backlog as "not needed" so the port doesn't add one.
3. **(a) is needed for a real check, not to avoid a crash.** `PythonLibSpace` and `RustLibSpace` only add `registry-has-version` for their own registries, so `bake check-deploy --registry npm` today has no checks and never calls `lookup_release`. bakefile 0.0.111's generated jobs don't run `check-deploy` at all. That arrives with bakefile `482fafd8`, which is unreleased, on branch `finish-build-deploy-zerv-npm`. `registry.py` is plain functions with no class to subclass, so `bakelib_next/spaces/lib/registry.py` adds an npm lookup function and the npm Space's own check step calls it. The port turns it into an `npm` branch of `lookup_release`.
4. **(c) is confirmed by reading the code.** `scripts/mixins/github_release.py` already adds a downstream `RegistryJob` through `_get_registry_jobs()`, and `cd.yml` renders it as `deploy-github-release`. `id-token: write` is the same `TokenPermission` mechanism that `bakelib/spaces/python/lib.py:TRUSTED_PUBLISHING` uses. PR 3 adds a render test that proves it for npm.
5. **"Already exists" is checked before the upload, not parsed from the error.** Verdaccio answers a re-publish with `E409 ... this package is already present` (measured). The npm client refuses with "You cannot publish over the previously published versions" (npm/cli source). Each upload is therefore preceded by `npm view <pkg>@<version> version`. That check works the same on both registries and is what makes a re-run safe.
6. **The deploy job needs npm 11.5.1 or later.** Generated deploy jobs get their tools from mise, and `mise.toml` has no node, so they would use the runner's preinstalled npm. PR 2 adds node to mise.

## Prototype evidence (measured, 2026-12-14)

The prototype ran in `/tmp/npm-proto`, outside the repo, against `verdaccio/verdaccio:6` (`sha256:12aa308710fa...`) with node 26.15 and npm 11.21.3. Inputs were `nodejs/scripts/platform-packages.ts`, a host binary from `target/debug`, and empty files for the other 7 targets.

- I packed the 9 tarballs twice, and all 9 sha256 values were identical. So a job that repacks from the same artifacts publishes the same bytes as the rehearsal did.
- With a config of `publish: $anonymous`, the npm client still refused with `ENEEDAUTH`. A dummy `//localhost:4873/:_authToken=rehearsal` in a throwaway userconfig fixed it.
- 8 platform packages, then `zerv-version`, all with `--tag next`. After that, `npm install zerv-version@next` installed only `@wisl/zerv-darwin-arm64`, and `npx --no-install zerv --version` printed `zerv 0.0.0`.
- Publishing a prerelease without `--tag` failed with "You must specify a tag using --tag when publishing a prerelease version."
- Verdaccio's `dist.integrity` equalled the local `sha512` of the tarball.
- Gotcha: npm reads `npm publish tgz/x.tgz` (no leading `./`) as a GitHub shorthand. Always pass `./` or absolute paths.

## npm trusted publishing: answers from npm's docs (fetched 2026-12-14)

**(a) What it matches on.** "Organization or user (required)… Repository (required)… Workflow filename (required)… Environment name (optional)". There is no branch or ref field. For a reusable workflow, "validation checks the calling workflow's name instead of the workflow that actually contains the publish command." ([docs.npmjs.com/trusted-publishers](https://docs.npmjs.com/trusted-publishers))

- Conclusion: a `pull_request` run of `ci.yml` from a branch in this repo can publish if `ci.yml` is configured. So the label `if:` in `ci.yml` is the only gate, and fork PRs get no `id-token`.
- Caveat: the same page has a switcher with two texts. One says "Each package can have up to 10 trusted publisher connections". The other says "Each package can only have one trusted publisher configured at a time". The `npm trust` doc says "Currently, the registry only supports one configuration per package" ([npm-trust](https://docs.npmjs.com/cli/v11/commands/npm-trust)).
- Whether one package can trust both `ci.yml` (prerelease) and `cd.yml` (`latest`) is unproven. Step H1 settles it.

**(b) Must the package exist first?** Yes. Under the `npm trust` prerequisites: "Package must exist: The package you're configuring must already exist on the npm registry." The website path also starts from package settings. Scoped packages default to private, so the first publish needs `npm publish --access public` ([scoped public packages](https://docs.npmjs.com/creating-and-publishing-scoped-public-packages)). Each of the 8 `@wisl/zerv-*` packages therefore needs one manual first publish. `zerv-version` already exists.

**Facts that shape the human steps** (same sources unless linked):

- "A newly created trusted publisher configuration must complete its first successful publish within 2 days." Configure trust only when PR 4 is ready to label.
- "Allowed actions": tick `npm publish`, otherwise CI can only stage.
- The npm CLI must be 11.5.1 or later and Node 22.14.0 or later. Runners must be GitHub-hosted. Provenance is automatic for a public repo.
- "`repository.url` … must exactly match your GitHub repository." The platform packages and `zerv-version` both use `git+https://github.com/wislertt/zerv.git`.
- "Require 2FA and disallow tokens" leaves trusted publishing working. Turn it on after the first release.
- Unpublish is possible only within 72h, and "Once `package@version` has been used, you can never use it again" ([unpublish policy](https://docs.npmjs.com/policies/unpublish)). npm normalizes `+build` metadata away, so two versions that differ only after `+` collide.

## Data shape

- **Publish phases:** a list of phases, each a list of tarball paths: `[[8 platform tarballs], [zerv-version tarball]]`. A phase starts only after the previous one finished. Within a phase, each tarball is skipped when `npm view <name>@<version>` already finds it.
- **Dist-tag:** derived from the version. A version with a prerelease part gets `next`, and any other version gets `latest`. A version with `+` build metadata is refused before packing (fact above).
- **Registries:** `verdaccio` (Test registry: started and removed by the step, dummy token, no permissions) and `npm` (trusted publishing: `id-token: write`, no token). Both use `dist="by-target"` and a semver `--version`.

## Where code goes

- `bakelib_next/spaces/node/lib.py`, `NodeLibSpace(BaseLibSpace)`. This is the generic part. It owns the `verdaccio` and `npm` registries and their `RegistryJob`s, the phase publisher with skip-if-present, the dist-tag rule, starting and removing Verdaccio, and the `npm` check-deploy step. A downstream Space supplies two hooks: `_npm_publish_phases(version) -> list[list[Path]]` and `_npm_rehearse(registry_url, version)`.
- `bakelib_next/spaces/node/npm.py`, `NpmPublisher(Publisher)`. Mirrors `bakelib/spaces/python/pypi.py` and `rust/crates.py`.
- `bakelib_next/spaces/lib/registry.py`: the npm version lookup.
- `scripts/mixins/npm.py`, `NpmMixin` (zerv-specific). Extracts the binaries with `_extract_release_binaries`, runs `platform-packages.ts`, `bun run build`, `npm pack`, and returns the two phases. Its rehearsal hook installs `zerv-version` and checks that `zerv --version` starts with `zerv `.
- `bakefile.py` keeps importing bakelib, and `NpmMixin` subclasses `NodeLibSpace`.
- Tests go in `tests/unit/bakelib_next/...` and `tests/unit/scripts/mixins/test_npm.py`.

## PRs in landing order

| PR  | Title                                                        | Depends on        | Owner review before merge |
| --- | ------------------------------------------------------------ | ----------------- | ------------------------- |
| 1   | feat(npm): rehearse the npm release on a local Verdaccio     | trunk             | yes                       |
| 2   | ci: run the Verdaccio rehearsal on every PR and release      | 1                 | yes                       |
| 3   | feat(npm): npm registry with trusted publishing and a lookup | 1 (parallel to 2) | yes                       |
| H   | human steps H1 to H3                                         | 3                 | owner does them           |
| 4   | ci: publish an npm prerelease from pre-release-labelled PRs  | 2, 3, H           | yes, plus label approval  |
| 5   | ci: publish npm `latest` from main                           | 4 (or H1 result)  | yes, the merge publishes  |
| 6   | feat(verify-release): check npm                              | 5                 | yes                       |
| 7   | docs: npm install and the JS/TS API page                     | 5 (parallel to 6) | yes                       |

PR 2 and PR 3 touch different files (`mise.toml`, `ci.yml`, `cd.yml` versus `bakelib_next/`, `wheel.py`), so both can branch once PR 1 has landed. Every PR adds its `bakelib_next` items to the backlog checklist.

### PR 1: Verdaccio rehearsal, local

- [ ] Depends on: trunk.
- [ ] Files: `bakelib_next/__init__.py`, `bakelib_next/spaces/node/{lib,npm}.py`, `scripts/mixins/npm.py`, `bakefile.py`, `tests/unit/bakelib_next/spaces/node/test_lib.py`, `tests/unit/scripts/mixins/test_npm.py`, `.tracker/backlog/npm-publish.md`.
- [ ] Change: `bake deploy --registry verdaccio --version V` performs the following, in order:
    1. Pack the 9 tarballs from `artifacts/dist-*`.
    2. Start Verdaccio by `docker run` with a pinned digest.
    3. Publish the first phase's first 3 tarballs, to stage a partial failure.
    4. Publish all phases, then all phases again, which should upload nothing.
    5. Install `zerv-version@V` into a temp project and run `zerv --version`.
    6. Remove the container even if a step failed.
- [ ] Only `verdaccio` is registered. There is no `npm` registry and no workflow change.
- [ ] Backlog: add a "bakelib_next to port" checklist with `NodeLibSpace`, `NpmPublisher`, the Verdaccio Test registry, and "(b) service container: not needed".
- [ ] Result you see: a local log with 3 uploads, then 6 uploads and 3 skips, then 9 skips, `zerv <V>`, and `docker ps` empty afterwards.
- [ ] Unit: the phase order; skip-if-present with `npm view` mocked (3 present, so 6 uploaded); the dist-tag rule; refusal of `+` versions; the `--plan` output of `bake deploy --registry verdaccio`.
- [ ] Live: `gh run download <latest green ci run> -p 'dist-*' -D artifacts`, then `bake deploy --registry verdaccio --version 0.0.1-rehearsal.1`. Passes when the log matches the line above and the exit code is 0. Negative check: break one platform package name in a scratch edit and confirm the install-and-run step fails with a non-zero exit, then revert.
- [ ] Perf: rehearsal wall time on a warm Docker image. Measure the baseline first (no rehearsal exists, so the baseline is the PR's own first run), and fail if it exceeds 3 minutes.

### PR 2: Verdaccio rehearsal in CI

- [ ] Depends on: PR 1.
- [ ] Files: `scripts/mixins/wheel.py` (`_get_deploy_jobs`: `DeployJob("ci", "verdaccio")` and `DeployJob("cd", "verdaccio")`), `mise.toml` (node), and the regenerated `.github/workflows/{ci,cd}.yml` from `bake mc`.
- [ ] Change: every PR and every CD run gets a `deploy-verdaccio` job. `ci_build = "always"` already gives unlabelled PRs the artifacts.
- [ ] Result you see: a green `deploy-verdaccio` job on the PR itself.
- [ ] Unit: `bake lint` (jactionlint) passes on the regenerated files.
- [ ] Live: the PR's own run. Passes when the job log has the PR 1 sequence, `npm --version` is 11.5.1 or later, and the step reports `zerv <PR version>`. Negative check: a throwaway commit that breaks `optionalDependencies` turns the job red. Drop that commit before review.
- [ ] Perf: `deploy-verdaccio` duration from `gh run view`, against `deploy-test-pypi` on the same run. Fail if it is more than 3 minutes longer.

### PR 3: npm registry, trusted publishing, check-deploy lookup (pieces a and c)

- [ ] Depends on: PR 1.
- [ ] Files: `bakelib_next/spaces/node/{lib,npm}.py`, `bakelib_next/spaces/lib/registry.py`, `scripts/mixins/wheel.py` (`check_deploy` takes its version format from the publisher, and the `RegistryOption` help lists npm and verdaccio), tests, and the backlog.
- [ ] Change: registers `npm` with `RegistryJob({"id-token": write}, dist="by-target", publisher=NpmPublisher)`. Adds the npm check-deploy step, which looks up all 9 packages at V with a bounded retry. No `DeployJob` is added yet, so no workflow changes.
- [ ] Backlog: entries for the npm lookup (a), the npm `RegistryJob` with `id-token` (c), and the semver version format in `check_deploy`.
- [ ] Result you see: `bake deploy --registry npm --dry-run` prints 9 `npm publish --dry-run --tag next` lines in phase order.
- [ ] Unit: a render test where `DeployJob("cd", "npm", after=("verdaccio",))` yields `id-token: write # upload by trusted publishing` and `needs: [build, zerv-versioning, deploy-verdaccio]`; the lookup against a mocked HTTP response.
- [ ] Live, read-only on npmjs:
    1. `bake check-deploy --registry npm --version 0.0.0` reports `zerv-version 0.0.0` present and all 8 `@wisl/zerv-*` missing, with exit 1.
    2. `bake deploy --registry npm --dry-run --version 0.0.1-rc.0` on downloaded artifacts prints the 9 dry-run publishes.
    3. `npm view zerv-version versions` is unchanged before and after.
- [ ] Perf: none (no hot path).

### H: human steps (owner only, after PR 3 merges)

- [ ] **H1.** On npmjs.com, under `zerv-version` → Settings → Trusted publishing, check whether a package can hold two GitHub publishers (`ci.yml` and `cd.yml`). If it can, PR 4 then PR 5. If only one, drop PR 4, configure `cd.yml` only, and make PR 5 the first real publish (the rehearsal still gates it). I'll ask you which path before PR 4.
- [ ] **H2.** Publish a `0.0.0` placeholder of each of the 8 `@wisl/zerv-*` packages with `npm publish --access public`, answering the 2FA prompt. Before you start, I generate the 8 placeholder folders (name, version `0.0.0`, `repository.url`, a "placeholder" description, and no binary) under a gitignored path, and hand you the 8 commands.
- [ ] **H3.** Within 2 days of the planned PR 4 label, add the trusted publisher to all 9 packages: user `wisl`, repo `wislertt/zerv`, workflow `ci.yml` (plus `cd.yml` if H1 allows), no environment, Allowed actions including `npm publish`. Use the website or `npm trust github` (npm 11.15 or later; check its flags with `npm trust --help`).
- [ ] **H4 (at PR 4).** Approve the real prerelease and add the `pre-release` label. The label already exists.

### PR 4: real npm prerelease from a labelled PR

- [ ] Depends on: PR 2, PR 3, and H1 to H3.
- [ ] Files: `scripts/mixins/wheel.py` (`DeployJob("ci", "npm", when="pre-release-label", after=("verdaccio",))`), the regenerated `ci.yml`, and the backlog.
- [ ] Change: a labelled PR publishes `X.Y.Z-<pre>` with `--tag next` after its rehearsal passes.
- [ ] Before labelling: read the version the unlabelled run's `deploy-verdaccio` used, and the labelled schema's `semver`. Confirm the labelled schema's version has no `+`, because the PR 1 guard would refuse it.
- [ ] Result you see: 9 packages on npm at the PR version under `next`. `latest` stays on `0.0.0` for `zerv-version`.
- [ ] Unit: the render test for the ci job: `if:` on the label, and `needs` includes `deploy-verdaccio`.
- [ ] Live, with the owner's approval:
    1. The labelled run is green.
    2. `npm view <each of 9>@V version` returns V.
    3. `npm view zerv-version time --json` puts V's timestamp after all 8 platform packages' timestamps.
    4. `npm view zerv-version@V dist.attestations` is non-empty (provenance).
    5. `docker run --rm node:24 npx -y zerv-version@V --version` prints `zerv V`, and the same command on the macOS host does too.
    6. A "Re-run failed jobs" of `deploy-npm` is green, with 9 skips.
- [ ] Perf: `deploy-npm` duration, as a record only.

### PR 5: `latest` from main

- [ ] Depends on: PR 4 (or H1's single-publisher path).
- [ ] Files: `scripts/mixins/wheel.py` (`DeployJob("cd", "npm", after=("verdaccio",))`), the regenerated `cd.yml`, and the backlog.
- [ ] Change: every CD release publishes to npm with `latest`, after its rehearsal.
- [ ] Result you see: the first CD run after merge that cuts a release puts all 9 packages on npm at the release version under `latest`.
- [ ] Unit: the render test for the cd job.
- [ ] Live: the CD run, then the same `npm view` and container checks as PR 4 with `zerv-version@latest`, and `npm view zerv-version dist-tags`. This also closes the acceptance criteria.
- [ ] Perf: none.
- [ ] Note: merging publishes for real at the next release, so merging is the owner's call.

### PR 6: verify-release covers npm

- [ ] Depends on: PR 5.
- [ ] Files: `.claude/skills/verify-release/`.
- [ ] Change: an npm check that confirms the 9 versions and dist-tags, and an install smoke test in `node:24` containers on linux x64 and arm64 (glibc and musl).
- [ ] Live: run the skill against the PR 5 release. Pass means all checks are green.

### PR 7: docs

- [ ] Depends on: PR 5.
- [ ] Files: `docs/site/getting-started/*` (npm install), a JS/TS API page under `docs/site/library/`, and test-backed examples per `AGENTS.md`.
- [ ] Change: npm appears in the install docs, and the JS/TS API page covers async and sync calls and `ZervError.kind`. Add `ZervError` and `.kind` to the Python API docs if they're missing.
- [ ] Verification: `bake test` covers every example, and the docs site renders locally.

### After the first real release (owner)

- [ ] `npm deprecate zerv-version@0.0.0 "placeholder"`, and the same for each of the 8 `@wisl/zerv-*@0.0.0` placeholders.
- [ ] Turn on "Require 2FA and disallow tokens" for all 9 packages.
- [ ] Confirm the backlog's `bakelib_next` checklist is complete. It is ported to bakefile later.

## Still unproven

- OIDC and provenance on the real registry, until PR 4 (or PR 5) runs.
- Whether one package can trust both `ci.yml` and `cd.yml` (H1).
- The labelled-PR semver shape (checked before H4).
- Installs on Windows and on Linux arm64/musl from npm: the rehearsal runs on ubuntu x64 only. PR 6's verify-release covers the Linux variants. Windows relies on the existing `test / js (windows-*)` legs, which test resolution, not the published packages.
- Out of scope here, though the backlog lists it: one secret-handling scheme for every registry, and `bake -n publish` reading no secret. That needs its own plan.
