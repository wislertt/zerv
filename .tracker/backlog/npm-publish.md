# Publish zerv to npm, verify-release, npm and JS docs

Status: needs-triage

Moved out of the `npm-and-library-api` spec on 2026-12-06 (they were tickets 06 and 08). Blocked by bakefile's stepped publish (bakefile `.tracker/backlog/stepped-publish.md`, section "Use case: zerv on npm"). The package itself (JS/TS API, platform packages, binary resolution) is built and tested in that spec without being published. When stepped publish lands, turn this note into a small spec.

## Decided

- Publish from the CD run on the stepped-publish shape: build the 8 platform packages and the main `zerv-version` package from the `build-bin` artifacts with the platform-package script, then one upload job pushes all platform packages first and `zerv-version` last.
- The same git-tag version as PyPI and crates.io, from the same CD run.
- The npm channel fails if any package fails. A version already on npm counts as success, so a re-run is safe.
- npm trusted publishing (OIDC, with provenance). The upload job needs `id-token: write`. No npm token stored.
- CI generation of the platform packages is not wired yet (ticket 05 left it here). `build-bin` only uploads binaries to the GitHub release, so the CD run needs `build-bin` to also upload its binaries as workflow artifacts (named by `asset_name`), then a job that downloads them into one directory and runs `node nodejs/scripts/platform-packages.ts --binaries <dir> --out <dir> --version <tag version> --main-package nodejs`, builds `dist/`, and packs all 9 packages for the upload job.
- Rehearse before the real upload, as `publish-test-pypi` does for PyPI. npm has no TestPyPI, so the CD run publishes all 9 packages in order to a throwaway Verdaccio registry (a Docker service container), installs `zerv-version` from it on the runner and runs `zerv --version`, and only then publishes to npmjs.com. The rehearsal catches ordering, manifest and `optionalDependencies` mistakes. It cannot test OIDC or provenance, which only work against the real registry: the first real release covers those, or a one-off `--tag next` prerelease if a dry run on the real registry is wanted.
- Extend the `verify-release` skill with an npm check (package versions, an install smoke test in a container).
- Docs: add npm to the install docs and a JS/TS API page (async and sync, `ZervError.kind`), each example backed by a test. Add `ZervError` and `.kind` to the Python API docs if not already there.

## From bakefile's build-deploy grilling (2026-12-12)

- Build the npm Space in `bakelib_next` first, on bakelib's stepped `build`/`deploy`; it moves to bakelib once its shape holds or a second repo needs npm. `build` packs the 9 tarballs with the version in each `package.json`; `deploy` publishes the tarballs in phase order (platform packages, then `zerv-version`); the rehearsal is a Test registry (Verdaccio).
- Decide whether the release binaries come out of bakelib's shared `build` matrix instead of a second 8-leg `build-bin.yml`, since this work collects those binaries too.
- No stored token for any Registry: PyPI and TestPyPI by trusted publishing from jobs generated into `ci.yml`/`cd.yml`, crates.io by trusted publishing from `publish-crates.yml`. That settles "Secret management for every registry" below.

## Secret management for every registry

In scope for the spec: one way of handling publish secrets across npm, PyPI, TestPyPI and crates.io, in CD and on a local machine. Not decided yet.

Today (checked 2026-12-07 on `feat/library-apis-and-language-folders`):

- CD: repository secrets `TEST_PYPI_API_TOKEN`, `PYPI_API_TOKEN` and `CARGO_TOKEN` go from `.github/workflows/cd.yml` into `publish-pypi.yml` and `publish-crates.yml`, which pass them to `bake publish` as `BAKE_PUBLISH_TOKEN`. An empty token makes the publish a registry dry run.
- Local: bakelib 0.0.96 `BaseLibSpace` (through `SecretUtils`) caches the token per registry under `publish-token-<registry>` in the system keyring. It does so even on `bake -n publish`, so a dry run leaves a lasting side effect outside the repo. The unit tests swap in an in-memory keyring (`tests/unit/conftest.py`) so they never touch the real one.
- npm: trusted publishing (OIDC), no stored token (see Decided).

To decide:

- Move local secrets to fnox, the pattern used in dotfiles and agent-home: a root `fnox.toml` with references only, Bitwarden Secrets Manager as the source, `FnoxSpace` in `bakefile.py`, `bake setup-fnox` once per machine, `bake secret get`. This replaces the keyring cache. Whether the change belongs in bakelib (staged in `bakelib_next` first) or in zerv's bakefile.
- Use trusted publishing (OIDC) for PyPI and TestPyPI, and for crates.io if it supports it, so CD stores no registry tokens at all. Check each registry's docs. Whatever has no OIDC keeps a repository secret, ideally behind a GitHub environment (the `secrets-outside-env` ignores in `cd.yml` mark where).
- A dry run (`bake -n publish`) reads no secret and writes nothing outside the repo.

## Human steps

- [x] Claim `zerv-version` on npm: placeholder `0.0.0` published on 2026-12-06 (2FA with a security key on the publishing account). The registry briefly showed `0.0.0-stage` while processing, then settled to `0.0.0` as `latest`.
- Platform packages use the personal `@wisl` scope, which needs no setup or placeholders. An npm org (for co-maintainers, handover or branding) can come later. Moving means new package names in one release, with no change for users.
- [ ] Configure trusted publishing (GitHub Actions OIDC, repo `wislertt/zerv`, the publish workflow) on `zerv-version` and on each `@wisl/zerv-*` package. Check npm's docs for whether a package must exist before a trusted publisher can be added. If so, the first release of each platform package needs a manual or token publish.
- [ ] After the first real release, deprecate the placeholder: `npm deprecate zerv-version@0.0.0 "placeholder"`.

## Acceptance criteria (when this becomes a spec)

- A release puts all 9 packages on npm at the tag version, with the main package last
- The Verdaccio rehearsal runs before the real upload and blocks it on failure
- Re-running the upload after a partial failure succeeds
- `verify-release` covers npm
- Every registry gets its secret the same documented way in CD and locally, and `bake -n publish` reads no secret and writes nothing outside the repo
- Install docs list npm, and the JS/TS API page has tested examples
