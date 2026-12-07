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
- Install docs list npm, and the JS/TS API page has tested examples
