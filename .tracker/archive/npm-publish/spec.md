# Spec: publish zerv to npm

Status: resolved

Replaces the backlog note `npm-publish.md` (deleted 2026-12-14). Tickets are in `issues/`. Each ticket adds its generic pieces to "bakelib_next to port" at the end of this spec.

## Problem Statement

zerv ships to PyPI, crates.io and GitHub releases, but not to npm.

- A JS/TS user can't `npm install zerv-version` and get a working CLI or library.
- The package itself is built and tested: the JS/TS API, the 8 Platform packages and the binary resolution. Nothing publishes it.
- The only thing on npm is the `zerv-version@0.0.0` Placeholder.
- npm has no Test registry like TestPyPI, so a mistake in package order, a manifest or `optionalDependencies` would first show up as a broken install of a permanent, public version.
- A version number can never be reused, and unpublish works only for 72h.
- The release must not depend on a stored npm token.

## Solution

Every CD release publishes the 8 Platform packages, and then the Main package, to npm at the tag version under `latest`. It uses trusted publishing, with no token. The two Publish phases come in that order.

Every CI and CD run also runs a Rehearsal on `local-npm`, a throwaway Verdaccio on the runner:

- It publishes all 9 packages in phase order.
- It installs `zerv-version` and runs `zerv --version`.
- It runs alongside the real upload and does not gate it: the PR branching strategy is the gate, and the PR's own Rehearsal run is where a packaging break shows.

Every PR runs the Rehearsal too. A PR carrying the `pre-release` label also publishes a real npm prerelease under the `next` dist-tag, the same way it publishes to TestPyPI.

A version already on the registry counts as uploaded, so re-running a failed upload finishes the job. `verify-release` checks npm, and the docs show npm installs and the JS/TS API.

The generic parts are built in `bakelib_next` and listed in this spec's "bakelib_next to port" checklist, so they can be ported to bakefile after the first real release.

## User Stories

1. As a JS/TS developer, I want to `npm install zerv-version`, so that I can call zerv from Node without installing Rust or Python.
2. As a JS/TS developer, I want npm to install only the Platform package for my OS, CPU and libc, so that the install stays small.
3. As a JS/TS developer, I want `npx zerv-version --version` to print the release version, so that I can trust the binary matches the package.
4. As a JS/TS developer, I want `zerv-version@latest` to always resolve to a full release, so that I never get a prerelease by accident.
5. As a JS/TS developer, I want prereleases under `next`, so that I can opt into them on purpose.
6. As a JS/TS developer, I want the same version on npm as on PyPI and crates.io, so that every channel describes the same build.
7. As a JS/TS developer, I want provenance on every published package, so that I can check it was built from `wislertt/zerv`.
8. As a JS/TS developer on linux musl or arm64, I want a matching Platform package, so that zerv runs in Alpine and on ARM servers.
9. As a JS/TS developer, I want an install page and a JS/TS API page with working examples, so that I can start without reading the source.
10. As a maintainer, I want the Main package published only after all 8 Platform packages, so that no user installs a Main package whose optional dependencies are missing.
11. As a maintainer, I want a Rehearsal on a throwaway registry on every CI and CD run, so that ordering, manifest and `optionalDependencies` mistakes fail CI and not users.
12. As a maintainer, I want the real upload not to wait for the Rehearsal, so that a release is not slowed by a check the PR already ran.
13. As a maintainer, I want the Rehearsal to run on every PR, so that I find packaging breaks before merging.
14. As a maintainer, I want to run the same Rehearsal locally with one command, so that I can debug it without pushing.
15. As a maintainer, I want the Rehearsal to clean up its registry container even when it fails, so that local runs leave nothing behind.
16. As a maintainer, I want a re-run after a partial failure to skip the packages that are already up and upload the rest, so that a flaky network never leaves a release half done.
17. As a maintainer, I want the Rehearsal itself to stage a partial failure and recover, so that every run proves the re-run path.
18. As a maintainer, I want to publish with trusted publishing and no stored token, so that there's no npm secret to leak or rotate.
19. As a maintainer, I want a labelled PR to publish a real prerelease under `next`, so that I can test OIDC and provenance before a `latest` release.
20. As a maintainer, I want `latest` published only from `main`, so that PR runs never move what users get by default.
21. As a maintainer, I want versions with `+` build metadata refused before packing, so that two builds never collide on one npm version.
22. As a maintainer, I want a prerelease always to carry an explicit dist-tag, so that npm never rejects it and `latest` never moves by accident.
23. As a maintainer, I want `check-deploy --registry npm` to report each of the 9 packages as present or missing at a version, so that I can confirm a release without clicking through npmjs.com.
24. As a maintainer, I want `deploy --registry npm --dry-run` to print the 9 publish commands in order, so that I can review a release before it happens.
25. As a maintainer, I want `--plan` to list the Rehearsal steps, so that I can see what a deploy will do.
26. As a maintainer, I want the deploy job to use a known npm version from mise, so that trusted publishing doesn't depend on the runner image.
27. As a maintainer, I want the 8 Platform package Placeholders prepared for me, so that my manual first publish is 8 copy-paste commands.
28. As a maintainer, I want a list of the human steps in order with their deadlines, so that the 2-day trusted-publisher window doesn't lapse.
29. As a maintainer, I want `verify-release` to check npm versions, dist-tags and container installs, so that one command covers every channel.
30. As a maintainer, I want the Placeholders deprecated and token publishing disallowed after the first release, so that the packages are locked to trusted publishing.
31. As a bakefile maintainer, I want every generic npm piece listed in one checklist, so that I can port it to bakelib after it has proven itself in zerv.
32. As a bakefile maintainer, I want the generic part to be a Space with two hooks and no zerv names, so that another repo can publish its own npm packages with it.
33. As a reviewer, I want each ticket to end in a check I can rerun, so that I can approve it from evidence.

## Implementation Decisions

### Landing model

Owner's decision of 2026-12-14, following the integration-branch rule of the issue tracker.

- `feat/npm-publish` is the integration branch. Each ticket branches from it and merges back locally, after the owner reviews the ticket's commits. Status changes travel with each merge.
- After the first ticket merges, and with the owner's approval, the branch is pushed and one **draft PR `feat/npm-publish` → `main`** is opened.
    - That PR's CI runs on every push. It is the live check for the CI Rehearsal and the real prerelease.
    - CI gates the deploy jobs on the label, not on the branch. Labelling this PR `pre-release` therefore publishes the real npm prerelease, and TestPyPI too, as it does today.
- The CD npm job goes live only when that PR is squash-merged into `main`. The first `latest` release, and the tickets that depend on it, are resolved on `main` after the merge.

### Data shape

- **Publish phases:** an ordered list of phases, each a list of tarballs: first the 8 Platform package tarballs, then the Main package tarball. A phase starts only after the registry serves every package of the previous one: npm accepts a publish with `202` and serves it minutes later, out of order. Within a phase, a tarball whose `name@version` is already on the registry is skipped.
- **Already on the registry:** checked by asking the registry for `name@version` before each upload. Error text isn't parsed, because the two registries word their errors differently.
- **Dist-tag:** derived from the version. A version with a prerelease part gets `next`, and any other version gets `latest`. A version with `+` build metadata is refused before packing.
- **Registries:**
    - `local-npm`: the Test registry, a throwaway Verdaccio. The deploy step starts it as a container from a pinned digest, uses a dummy token, and always removes it. It needs no job permissions.
    - `npm`: trusted publishing with `id-token: write` and no token.
    - Both take the release binaries from the per-target build artifacts and a semver `--version`.

### Where code goes

- **`NodeLibSpace`**, in `bakelib_next`, mirroring bakelib's layout and subclassing `BaseLibSpace`. This is the generic part. It owns:
    - the two registries and their `RegistryJob`s,
    - the phase publisher with skip-if-present,
    - the dist-tag rule and the `+` refusal,
    - starting and removing Verdaccio,
    - the npm check-deploy step.

    It exposes two hooks for a downstream Space:
    - `_npm_publish_phases(version)` returns the phases as lists of tarball paths.
    - `_npm_rehearse(registry_url, version)` runs the install-and-run check.

- **`NpmPublisher`**, in `bakelib_next`. A `Publisher` for npm, mirroring the PyPI and crates publishers. It accepts the two registries and uses the semver format.
- **npm version lookup**, in `bakelib_next`'s registry module. bakelib's registry lookups are plain functions, so this one is added next to them. At port time it becomes an `npm` branch of `lookup_release`.
- **`NpmMixin`** (zerv-specific) subclasses `NodeLibSpace`. It:
    - extracts the 8 binaries with the existing release-binary extraction,
    - runs the platform-package script, the JS build and `npm pack`,
    - returns the two phases.

    Its Rehearsal hook installs `zerv-version` and checks that `zerv --version` starts with `zerv `.

- **The bakefile** keeps importing bakelib. Nothing from bakelib is copied.
- **Deploy jobs:** `deploy-local-npm`, the Rehearsal, runs on every CI and CD run. `deploy-npm` runs on labelled PRs in CI and on every CD release, in parallel with the Rehearsal, by calling the reusable `deploy-npm.yml` (trusted publishing checks only the calling workflow). The workflows are regenerated, not hand-edited.
- **Tooling:** node goes in mise, so the deploy job gets npm 11.5.1 or later.

### Corrections to the original brief (checked at bakefile 0.0.111)

1. **No binary wiring.** The separate binary-build workflow is gone. Each build leg already uploads its wheel per target, and the existing extraction turns those into the 8 release binaries.
2. **(b) No Verdaccio service container.** The deploy step runs the container itself, so bakelib's generated deploy-job text works unchanged, and one command does the job locally and in CI. Recorded in "bakelib_next to port" as "not needed".
3. **(a) The npm lookup is needed for a real check, not to avoid a crash.** Today `check-deploy --registry npm` has no checks and passes vacuously. Generated jobs only start running `check-deploy` with an unreleased bakefile commit (`482fafd8`).
4. **(c) A downstream `RegistryJob` with `id-token: write` works.** The GitHub release registry is the precedent, and a render test proves it for npm.

## Testing Decisions

- A good test drives a `bake` command and asserts what a user would see:
    - which packages are uploaded or skipped, and in what order,
    - which dist-tag each gets,
    - what the command reports and its exit code,
    - whether the container is gone.

    It never asserts on a private method or the shape of a command string beyond what a user would read in a log.

- **Seam 1: the `bake` commands on a test Bakebook, with `Context.run` faked.**
    - A `FakeNpm` holds the registry state. It answers version lookups and records each publish with its dist-tag. The style follows the GitHub CLI fake in the GitHub release mixin tests.
    - The tests drive `deploy --registry local-npm|npm`, `check-deploy --registry npm`, `--plan` and `--dry-run`.
    - They cover:
        - the phase order,
        - skip-if-present (3 present, 6 uploaded),
        - the dist-tag rule,
        - the `+` refusal,
        - container removal after a failed step,
        - the present and missing report,
        - the dry-run output.
    - No test calls `NodeLibSpace` or `NpmMixin` methods directly, so one fake covers the generic and the zerv parts.
    - Prior art: the wheel mixin tests (a test Bakebook with the recorded-runs fixture) and the GitHub release mixin tests (a fake CLI with state).
- **Seam 2: the workflows generated by `bake mc`.** Render tests check that the npm deploy job calls `deploy-npm.yml` with `id-token: write`, does not need the Rehearsal job, and carries the label `if:` in CI. jactionlint, through `bake lint`, checks the regenerated files.
- **Live checks, not unit tests.** These stay as checkboxes on each ticket, each with a negative check where the ticket names one:
    - the real Docker and Verdaccio run, locally on downloaded CI artifacts and then in CI,
    - the read-only npmjs.com lookups,
    - the real prerelease and `latest` checks:
        - versions,
        - timestamp order,
        - provenance attestations,
        - container installs,
        - a "re-run failed jobs" that uploads nothing.
- Rehearsal wall time is recorded per ticket against a 3-minute budget.

## Out of Scope

- One secret-handling scheme for every registry, and `bake -n publish` reading no secret. It was left open in the deleted backlog note and needs its own spec.
- Porting `bakelib_next` to bakefile. This spec only completes the checklist.
- An npm org or a scope rename. `@wisl` stays.
- A Verdaccio service container in bakelib's generated jobs.
- Testing published installs on Windows. The existing Windows JS legs test binary resolution only.

## Further Notes

### Answers from npm's docs (fetched 2026-12-14)

**What trusted publishing matches on.** "Organization or user (required)… Repository (required)… Workflow filename (required)… Environment name (optional)". There is no branch or ref field. For a reusable workflow, "validation checks the calling workflow's name" ([trusted-publishers](https://docs.npmjs.com/trusted-publishers)).

- A `pull_request` run of `ci.yml` from a branch in this repo can publish. The label `if:` is the only gate, and fork PRs get no `id-token`.
- The docs disagree on how many publishers a package can have. One version of that page says "up to 10 trusted publisher connections", and another says "can only have one trusted publisher configured at a time". The `npm trust` doc says "the registry only supports one configuration per package" ([npm-trust](https://docs.npmjs.com/cli/v11/commands/npm-trust)). Ticket 07 (H1) settles it.

**Must the package exist first?** Yes: "The package you're configuring must already exist on the npm registry" ([npm-trust](https://docs.npmjs.com/cli/v11/commands/npm-trust)). Scoped packages default to private, so a first publish needs `--access public` ([scoped public packages](https://docs.npmjs.com/creating-and-publishing-scoped-public-packages)). Each of the 8 Platform packages needs one manual Placeholder publish. The Main package already has its Placeholder `0.0.0`.

**Facts that shape the human steps** (same sources unless linked):

- A new trusted-publisher configuration must publish successfully within 2 days.
- Allowed actions must include `npm publish`.
- The npm CLI must be 11.5.1 or later, with Node 22.14.0 or later. Runners must be GitHub-hosted. Provenance is automatic for a public repo.
- `repository.url` must match the repo exactly. Both package kinds already use `git+https://github.com/wislertt/zerv.git`.
- "Require 2FA and disallow tokens" leaves trusted publishing working.
- Unpublish is possible only within 72h, and "Once `package@version` has been used, you can never use it again" ([unpublish policy](https://docs.npmjs.com/policies/unpublish)). npm drops `+build` metadata.

### Prototype evidence (measured 2026-12-14)

The prototype used `verdaccio/verdaccio:6` at `sha256:12aa308710fae79576f9901bdcf5caf06dcb2abee52f6d6a25c2ee98fff32614`, node 26.15 and npm 11.21.3.

- Packing twice gives 9 identical sha256 values, so repacking from the same artifacts publishes the same bytes as the Rehearsal.
- Verdaccio still answers `ENEEDAUTH` under `publish: $anonymous`. A dummy auth token in a throwaway userconfig fixes it.
- Publishing the Platform packages and then the Main package under `next` works. Installing `zerv-version@next` pulls only the host's Platform package, and `zerv --version` runs.
- A prerelease without `--tag` fails: "You must specify a tag using --tag when publishing a prerelease version."
- A re-publish returns `E409 ... this package is already present`. Verdaccio's integrity hash equals the local sha512.
- npm reads a tarball path without `./` as a GitHub shorthand. Always pass `./` or absolute paths.

### Tickets

All code comes first, so the owner's steps fit into two sittings.

| #   | Ticket                                     | Who   | Blocked by     |
| --- | ------------------------------------------ | ----- | -------------- |
| 01  | Rehearse on local Verdaccio                | agent | none           |
| 02  | Rehearsal in CI                            | agent | 01             |
| 03  | npm registry, dry run, check-deploy lookup | agent | 01             |
| 04  | Wire the CI npm prerelease job             | agent | 02, 03         |
| 05  | Wire the CD npm `latest` job               | agent | 02, 03         |
| 06  | npm install docs and JS/TS API page        | agent | none           |
| 07  | Owner sitting 1: npm setup and label       | owner | 01, 04         |
| 08  | Verify the real prerelease                 | agent | 07             |
| 09  | verify-release covers npm                  | agent | 08             |
| 10  | Owner sitting 2: merge and release         | owner | 05, 06, 08, 09 |
| 11  | Verify the first `latest`, then archive    | agent | 10             |

Ticket 07's H1 answer picks the path. On the one-publisher path:

- 04 and 08 are dropped.
- Sitting 1 publishes and deprecates the Placeholders but configures no trust.
- Sitting 2 trusts `cd.yml` just before the merge.
- 09 runs against the first `latest` release after the merge.

### Still unproven

- OIDC and provenance on the real registry, until ticket 08 (or 11 on the one-publisher path).
- Whether one package can trust both `ci.yml` and `cd.yml` (ticket 07, H1).
- The version shape on the labelled integration PR. CI uses the `-dev` prerelease schema on a `feat/` branch. Ticket 04 checks for `+` before labelling.
- Installs from npm on Windows and on Linux arm64/musl. The Rehearsal runs on ubuntu x64 only. Ticket 09 covers the Linux variants.

## bakelib_next to port

Port these to bakefile after the first real npm release. Each ticket ticks its own entries.

- [x] `NodeLibSpace`: the registries, the phase publisher with skip-if-present, the dist-tag rule, the `+` refusal, and the two hooks (ticket 01)
- [x] `NpmPublisher` (ticket 01)
- [x] The Verdaccio Test registry, started and removed by the deploy step (ticket 01)
- [x] (b) A service container in generated deploy jobs: not needed (ticket 01)
- [x] The `npm-cli-check` step: npm 11.5.1 or later before packing, also in a dry run, in the Verdaccio and npm deploys (tickets 02 and 03)
- [x] (a) The npm version lookup, as an `npm` branch of `lookup_release` (ticket 03)
- [x] (c) The npm `RegistryJob` with `id-token: write` (ticket 03)
- [x] A third `NodeLibSpace` hook, `_npm_packages()`, the package names per Publish phase, so `check-deploy` needs no artifacts (ticket 03)
- [x] `check-deploy --registry npm` polls for what is missing or got no answer (a 5xx or a network error) every 10s for at most 600s, the same budget as the publisher's phase wait, since npm serves a new version minutes after upload, and reports each package `Present`, `Missing` or `Lookup failed` (ticket 03, review fixes)
- [x] `check_deploy` takes its version format from the publisher (ticket 03): bakelib's `BaseLibSpace.check_deploy` already does; only zerv's `WheelMixin.check_deploy` override needed it
- [x] The npm deploy jobs in CI and CD, each needing the Verdaccio job (tickets 04 and 05)
- [x] The upload-time skip-if-present fails on a failed `npm view` instead of reading it as absent; only `E404` means absent (review fixes)
- [x] `latest` only from the default branch: the npm deploy refuses a release version when `GITHUB_EVENT_NAME` is `pull_request`, before packing; Verdaccio is exempt (review fixes)
- [x] `deploy --registry local-npm --dry-run` starts no container and prints the publishes, like the npm dry run (review fixes)
- [x] A phase waits until the registry serves every package of the previous one (`npm view --prefer-online`, every 10s, at most 600s, then fails before the next phase); a publish refused for a version the registry then serves counts as a skip (ticket 12)
- [x] The Test registry is named `local-npm`; the npm upload is a reusable workflow, `deploy-npm.yml`, and does not need the Rehearsal job (ticket 13)
