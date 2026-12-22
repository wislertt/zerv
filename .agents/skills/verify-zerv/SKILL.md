---
name: verify-zerv
description: "Verify zerv before it is released, the way a user meets it. Builds the wheel from the checkout, installs it in a clean run folder, runs the e2e tests against it, then drives the CLI, the npm package, install.sh and the Rust crate, and checks the shared GitHub workflows other repos call. Use before a zerv PR is called ready (touched features) and before the merge to main that releases (every feature)."
---

# Verify zerv before a release

The unit is the `zerv` binary and the packages that carry it: the PyPI wheel, the npm packages and the crate. The `shared-*.yml` GitHub workflows, which other repos call, ship beside it: `features/shared-workflows.md` checks them through their CI results and needs no run folder. This skill drives a build of the checkout and publishes nothing. Read `features/README.md` before driving.

After a release, use `verify-release` instead: it checks the published channels.

## Artifact

Pick a run folder outside the checkout (`RUN`) and run, from the checkout:

```sh
.agents/skills/verify-zerv/scripts/prepare "$RUN"
```

- The run folder is outside the checkout, and is empty, prepared from this checkout, or new in a folder that exists: the marker `prepare` writes there, `.verify-zerv-run`, names the run folder and the checkout. `prepare` refuses any other folder, and a path with `..` or a newline, before it creates or deletes anything.
- It clones the checkout with its tags and uncommitted changes into `$RUN/src` and builds there, since `bake build` writes the version into its own tree. Never build in the user's checkout.
- The version is `99.0.0`, which no channel has published, so an install that falls back to a registry fails.
- It installs the wheel with `uv tool install` into `$RUN/tools` and `$RUN/bin`, and makes a sample git repo in `$RUN/sample`: tag `v1.2.3` on `main`, then one commit on `feature/login`.

## Launch

First `export RUN=<absolute run folder>`: each block finds `env.sh` through it. Then start each drive in a fresh `bash` with `. "$RUN/env.sh"`. It sets `RUN`, `WHEEL`, `ZERV` (the installed binary) and `ZERV_EXPECTED`, puts `$RUN/bin` first on `PATH` and hides the user's git config. Nothing keeps running between drives. Each run has its own folder, so two runs can share the machine.

## Doctor

Run before the first drive and after any failed one:

```sh
. "$RUN/env.sh" && command -v zerv && zerv --version && git -C "$RUN/src" remote
```

Pass only when the path is `$RUN/bin/zerv`, the version is `zerv 99.0.0` and no remote is listed. `0.0.0` means a build of the checkout is being driven: stop.

## E2E first

Run `features/e2e-suites.md`, then drive the sub-features marked `drive` in `features/README.md`. When a check you drive proves stable, move it into the repo's tests and mark it `e2e`.

## Drive

Each feature file holds its recipe. Run its blocks in order, each saved to a file and run as `bash -euo pipefail <file> </dev/null`; a block passes when it exits 0 and the output matches what the file says.

Drive one feature at a time in a run folder. The recipes need `timeout`: on a Mac that lacks it, install coreutils.

## Evidence

- Keep each drive's command, output and exit code in `$RUN/evidence/<feature>.log`.
- Judge by the installed files and the printed version as well as the exit code.
- Copy `$RUN/evidence/` to a folder outside `$RUN` and the checkout before cleanup.
- Never run `env`, `printenv` or `set -x` in a sweep: they print token values.

## Cleanup

From the checkout, never with `rm -rf` by hand:

```sh
.agents/skills/verify-zerv/scripts/cleanup "$RUN"
```

It deletes only a folder that holds this checkout's marker, so it refuses an empty or missing one too. Then check that the evidence copy still exists.

## PR evidence

End the run with one bullet for the PR body's Evidence section, in this form and nothing more; a rerun replaces it, and it names no local path and no token count:

`- **Verification sweep** (verify-zerv, <model>, at <short sha>): <N of M areas pass>. <Defects found, and where each was fixed, or "none">. <Environment limits, or nothing>.`

## Helpers

- `scripts/prepare <run-folder>`: builds, installs, makes the sample repo and writes `env.sh`. Shown under Artifact.
- `scripts/cleanup <run-folder>`: deletes the run folder. Shown under Cleanup.
- `scripts/run-folder.sh`: the marker check, sourced by both.
- `scripts/shared-interface-diff [base-ref]`: shows what changed for callers of the shared workflows, against `origin/main` by default. Shown in `features/shared-workflows.md`.

## Gates

- Touched features, before a PR is called ready: those whose code the branch changes (`git diff main...HEAD`).
- The repo's tests, in CI on every PR (`test.yml`), against the checkout's build.
- Every feature, before each merge to `main`: `cd.yml` runs semantic-release there and publishes.
- A feature's map entry is updated inside the PR that changes the feature.

## Wrong turns

When a step of this skill, its feature map or the skill that made it led you wrong, write each case as a line in the session's debrief, as the repo's debrief doc says:

- A step or map entry that was wrong or stale when run: **Stale steering**, naming the file, even when you fixed it in the same PR.
- A wrong verdict, a pass on a broken feature or a fail on a working one, found by this session or a later one: the fact starts `wrong verdict:`, under **Stale steering** when the fix is in the skill or map and under **Automated checks** when it is in the e2e tests. A wrong verdict is a wrong result, so the retro routes it at once.
- A drive step you did by hand that a helper or an e2e test could do: **Repeated work**.
- A mistake traced to `create-verification-skill` or `maintain-verification-skill`: the label of the fix it needs, with the fact naming that agent-home skill, so a retro in another repo routes it to agent-home.
- The tokens of a subagent that ran a verify pass ride on the line about that subagent, as the debrief doc says.
