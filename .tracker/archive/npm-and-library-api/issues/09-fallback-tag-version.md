# 09 Fallback tag version for untagged repos

Status: resolved
Blocked by: none
Spec: ../spec.md

## What to build

A `--fallback-tag-version <VERSION>` option shared by `flow` and `version` (next to `--tag-version` in the common overrides), also settable at the top level of the config file. The default stays an error: without the option, a git repo with no reachable valid tag still fails with `NoTagsFound`. With it, the value becomes the base version only when git finds no tag. Branch, commit hash, timestamp and dirty state still come from git.

Rules:

- **Distance** with no tag is the number of commits reachable from `HEAD`, as if the tag sat just before the root commit. Three commits give distance 3.
- **Precedence:** an explicit `--tag-version` beats the real tag, which beats `--fallback-tag-version`. Passing both flags on the command line is a clap conflict. `--distance`, `--dirty`, `--no-dirty` and `--clean` still apply on top.
- **Sources:** passing it on the command line with `--source stdin|none` is a validation error. From the config file, it is simply not applied for non-git sources.
- **Shallow clones:** with the fallback set, no tag found and a shallow repo, refuse with a new `ZervError` variant whose `kind` is `ShallowRepository`, and whose message suggests `fetch-depth: 0`. Without the fallback, the error stays `NoTagsFound`, but its message mentions shallowness when detected. Detect shallowness with `git rev-parse --is-shallow-repository`, replacing the `.git/shallow` file check, which misses worktrees and submodules.
- **No commits at all:** still an error.
- **Unparseable tags:** when the fallback applies, log a debug note with the number of reachable tags that failed to parse. The help text warns that a wrong `--input-format` or non-version tags also count as "no tag".
- The value is validated like `--tag-version`.

Also check `--tag-version` on an untagged git repo. From reading the code, `NoTagsFound` fires in the conversion from VCS data before overrides apply, so the troubleshooting page's "seed `--tag-version`" fix may not work. Write the integration test first. If it fails, fix it with the same distance rule.

## Acceptance criteria

- [x] Seam A tests (Docker-gated git fixtures): untagged repo with and without the option on `flow` and `version`, tagged repo ignores the option, conflict with `--tag-version`, non-git source error, config-file value, shallow repo refusal (`ShallowRepository`), shallow detection in a worktree, empty repo
- [x] Equivalence test: on the same untagged fixture, `flow --fallback-tag-version 0.0.0` gives exactly what bakefile's current fallback gives (`flow --source none --tag-version 0.0.0` with distance from `rev-list --count HEAD`, branch, hash and dirty passed in)
- [x] `--tag-version` on an untagged git repo has a test, and is fixed if broken
- [x] The troubleshooting page for no reachable tags lists `--fallback-tag-version`, and every fix on it is backed by a test
- [x] `ShallowRepository` is added to the documented `kind` list (shared with 03, whichever lands second)

## Comments

- 2026-12-06: Implemented on `ticket/09-fallback-tag-version`. `--fallback-tag-version` lives in `CommonOverridesConfig` (clap conflict with `--tag-version`), and `fallback_tag_version` at the config top level (skipped for an explicit non-git source). With no tag, git now reports distance = `rev-list --count HEAD`, so `--tag-version` on an untagged repo was broken (it failed with `NoTagsFound` before overrides) and is fixed by the same rule. `NoTagsFound` became `NoTagsFound { shallow: bool }` (the kind name is unchanged) and `ShallowRepository(String)` is new; shallowness comes from `git rev-parse --is-shallow-repository`. Dirty builds match bakefile's fallback except for the run-time `dev` timestamp. The `kind` list item stays open: ticket 03 had not merged, so whichever lands second adds `ShallowRepository`.
- 2026-12-06: Merged into `npm-and-library-api` after 03; `ShallowRepository` added to the error kind table in `docs/site/cli/zerv.mdx`.
