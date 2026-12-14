# 03: npm registry with trusted publishing, a dry run and the check-deploy lookup

Status: resolved

**What to build:** Three commands work against the real npm registry, read-only:

- `bake deploy --registry npm --dry-run --version V` prints the 9 publishes in Publish phase order, each with its dist-tag.
- `bake check-deploy --registry npm --version V` reports each of the 9 packages as present or missing at V, with a bounded retry, and exits non-zero when any is missing.
- `check-deploy` takes its version format from the registry's publisher.

The `npm` registry uploads by trusted publishing (`id-token: write`, no token). No deploy job is added yet.

**Blocked by:** 01

- [x] Seam 1 tests cover the dry-run output and the present, missing and retry reports.
- [x] Seam 2 render test: an npm deploy job needing the Verdaccio job renders with `id-token: write` and that `needs`.
- [x] Live check, read-only:
    - `check-deploy --registry npm --version 0.0.0` reports `zerv-version` present and all 8 Platform packages missing, then exits 1,
    - the dry run on downloaded artifacts prints the 9 publishes,
    - `npm view zerv-version versions` is unchanged afterwards.
- [x] Tick this ticket's entries in the spec's "bakelib_next to port".

## Comments

### 2026-12-14: implemented on `ticket/03-npm-registry`

**Code.** `npm` joins `NpmRegistry`. `NodeLibSpace` (`bakelib_next/spaces/node/lib.py`) adds:

- `NPM_JOB`, a `RegistryJob` with `id-token: write` ("upload by trusted publishing") and `dist="by-target"`;
- the deploy steps `npm-version-check` > `npm-pack` > `npm-publish`. `npm-publish` passes `--registry https://registry.npmjs.org/ --access public`, takes no token, and refuses to run outside GitHub Actions unless `--dry-run` (or `-n`) is given. `--dry-run` packs for real and prints `Would publish <spec> under <tag>` with its command, in Publish phase order, without lookups or uploads;
- the `registry-has-version` check-deploy step. It looks each package up by HTTP (`bakelib_next/spaces/lib/registry.py`, an `npm` branch in front of bakelib's `lookup_release`), retries what is missing after 10 s and 20 s, prints `Present` or `Missing` per package, and exits 1 when any is missing;
- a third hook, `_npm_packages()`: the package names per phase, so check-deploy needs no artifacts. `NpmMixin` reads them from `nodejs/src/platforms.ts` with node. The spec's port list records it.

`WheelMixin.check_deploy` takes the version format from `get_publisher(registry).version_format`, as bakelib's `BaseLibSpace.check_deploy` already does: npm and github-release get semver, PyPI pep440. `.gitignore` again has `!bakelib_next/spaces/lib/`. No deploy job is declared, so `bake mc sync` reports managed content up to date.

**Seam 1 tests** (`tests/unit/scripts/mixins/test_npm_publish.py`, `FakeNpm` now also fakes `urllib.request.urlopen` and `time.sleep`): `TestNpmDeploy` covers the dry run (9 publishes, phases in order, `next`, no upload), an upload skipping one present package, the refusal outside GitHub Actions, and the `+` refusal; `TestNpmCheckDeploy` covers all present, 1 present and 8 missing after bounded retries (only the missing are asked again), a package that shows on a retry, and the semver lookup of `1.2.3-rc.1`. Mutations: going back to pep440 fails the semver test; `CHECK_RETRY_DELAYS = ()` fails the 2 retry tests.

**Seam 2 test** (`TestNpmDeployJob`): a test Bakebook (the repo's `MyBakebook` with its own `_get_deploy_jobs`: verdaccio and npm in ci and cd, npm `after=("verdaccio",)`, ci npm on the pre-release label) renders `deploy-npm` with `needs` holding `build` and `deploy-verdaccio`, `permissions` `contents: read` and `id-token: write`, a semver `VERSION`, and in CI the `has_label` `if:`. Mapping `npm` to the Verdaccio job fails it. The committed workflows are untouched.

**Live checks**, read-only, macOS arm64, node 26.15.0, npm 11.21.3:

- `npm view zerv-version versions` before: `["0.0.0-stage", "0.0.0"]`.
- `bake check-deploy --registry npm --version 0.0.0`: exit 1 in 37.8 s.

    ```
    Retrying in 10s: 8 of 9 missing
    Retrying in 20s: 8 of 9 missing
    Missing @wisl/zerv-darwin-arm64@0.0.0
    Missing @wisl/zerv-darwin-x64@0.0.0
    Missing @wisl/zerv-linux-arm64@0.0.0
    Missing @wisl/zerv-linux-arm64-musl@0.0.0
    Missing @wisl/zerv-linux-x64@0.0.0
    Missing @wisl/zerv-linux-x64-musl@0.0.0
    Missing @wisl/zerv-win32-arm64@0.0.0
    Missing @wisl/zerv-win32-x64@0.0.0
    Present zerv-version@0.0.0
    ✗ 8 of 9 packages are not on npm at 0.0.0.
    ```

- `bake deploy --registry npm --dry-run --version 0.0.1-dryrun.1` on the `dist-*` artifacts of CI run 49190493055: exit 0 in 15 s. It printed 9 `Would publish ... under next` lines, the 8 `@wisl/zerv-*` packages and then `zerv-version@0.0.1-dryrun.1`, each with `npm publish <abs tgz> --tag next --registry https://registry.npmjs.org/ --access public`, and `npm-publish: 9 to publish, dry run`. A fresh worktree needs `bun install --cwd nodejs` first, or `npm-pack` fails with `tsc: command not found`.
- `npm view zerv-version versions` after: `["0.0.0-stage", "0.0.0"]`, unchanged. `./artifacts/` was deleted.
- `bake deploy --registry npm --version 1.2.3 --plan` lists `npm-version-check`, `npm-pack`, `npm-publish`.

No real publish was run. The refusal outside GitHub Actions is covered by a unit test only.

**Full run.** `uv run bake -c lint test`: exit 0 (lint 22 passed, test 7 passed in 3m58s).

**Review fixes** (branch `fix/review-findings`):

- `check-deploy --registry npm` retries a 5xx or network error like a missing package and reports what stays unanswered as `Lookup failed <spec>: <error>`, exit 1.
- The upload-time `npm view` fails the deploy on any error but `E404`, instead of uploading as if absent.
- `deploy --registry verdaccio --dry-run` packs and prints the 9 publishes; no container, no publish, no rehearsal.
- The npm deploy refuses `latest` on a `pull_request` run (`GITHUB_EVENT_NAME`), before packing. Verdaccio is exempt. The tests clear the variable so a CI `pull_request` run cannot fail them.
- `--registry` help lists `npm`.
- `TestNpmDeployJob` (a private-method render test) dropped; `tests/unit/test_deploy_workflows.py` now also checks `build` in needs and the exact `contents: read` + `id-token: write` permissions.
- Refactors: one set of pack steps and one publish-and-report helper for both registries, registry names from `NpmRegistry`, one install-and-run helper for smoke-js and the rehearsal (`bake smoke-js` passes), test class names and `FakeNpm` tidied, Verdaccio start error printed without markup.
