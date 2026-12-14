# 01: Rehearse the npm release on a local Verdaccio

Status: resolved

**What to build:** A maintainer runs `bake deploy --registry verdaccio --version V` against downloaded CI artifacts, and the whole npm release is rehearsed on a throwaway Test registry. The steps run in this order:

1. Pack the 9 tarballs.
2. Start Verdaccio from its pinned digest.
3. Publish part of the first Publish phase, which stages a partial failure.
4. Publish every phase, then every phase again.
5. Install `zerv-version@V` and run `zerv --version`.
6. Remove the container, even after a failed step.

Only the `verdaccio` registry exists after this ticket, and no workflows change. See the spec's "Data shape" and "Where code goes".

**Blocked by:** None (can start immediately)

- [x] Unit tests at seam 1 (a test Bakebook with `FakeNpm`) cover:
    - the phase order,
    - skip-if-present (3 present, 6 uploaded),
    - the dist-tag rule,
    - the `+` refusal,
    - container removal after a failed step,
    - the `--plan` output.
- [x] Live check on artifacts from the latest green CI run, with `--version 0.0.1-rehearsal.1`:
    - the log shows 3 uploads, then 6 uploads and 3 skips, then 9 skips, then `zerv 0.0.1-rehearsal.1`,
    - the exit code is 0,
    - `docker ps` is empty afterwards.
- [x] Negative check: break one Platform package name in a scratch edit, confirm the install-and-run step exits non-zero, then revert.
- [x] Perf: record the Rehearsal wall time on a warm image. It fails if over 3 minutes.
- [x] Tick this ticket's entries in the spec's "bakelib_next to port".

## Comments

### 2026-12-14: implemented on `ticket/01-verdaccio-rehearsal`

**Code.** `bakelib_next/spaces/node/` holds the generic part: `NodeLibSpace` (lib.py), `NpmPublisher` with the dist-tag rule, the `+` refusal and the phase publisher (npm.py), and the `Verdaccio` container (verdaccio.py). `NpmMixin` (`scripts/mixins/npm.py`) subclasses it and fills the two hooks. Skip-if-present asks `npm view <name>@<version> version` before each upload. No workflow changes: `bake mc sync` reports managed content up to date.

**Seam 1 tests.** `tests/unit/scripts/mixins/test_npm_publish.py`, 10 tests with `FakeNpm`: phase order, dist-tag (`latest`, `next`), the 3/6/9 reports, 3 present and 6 uploaded, the `+` refusal before packing, container removal after a failed publish and after a failed install-and-run, and `--plan`. Mutating the lookup to "never present" fails 6 of them, and flipping the dist-tag rule fails 2.

**Live check** on macOS arm64, Docker Desktop, node 26.15.0, npm 11.21.3, artifacts `dist-*` of CI run 49190493055 (green, `upgrade-bakefile-0.0.111`, 4f507fb), `bake deploy --registry verdaccio --version 0.0.1-rehearsal.1`:

```
✓ verdaccio-start      1.2s
✓ npm-publish-partial  3 uploaded, 0 skipped  6.2s
✓ npm-publish          6 uploaded, 3 skipped  11.2s
✓ npm-publish-again    0 uploaded, 9 skipped  5.3s
✓ zerv --version: zerv 0.8.57-alpha.81199.post.7
✓ npm-rehearse         2.7s
✓ close verdaccio      0.4s
✓ deploy  7 passed in 32.7s
```

Exit code 0, and `docker ps` printed no containers afterwards.

- Every upload went under `next`. Installing `zerv-version@0.0.1-rehearsal.1` added 2 packages: the Main package and the host's `@wisl/zerv-darwin-arm64`.
- `zerv --version` prints the version the binary was **built** with, `0.8.57-alpha.81199.post.7`, not `0.0.1-rehearsal.1`. The ticket expected the latter, which only holds when the artifacts were built at the version passed to `--version`. CI and CD do build at that version, so ticket 02 should see a match. The check stays "starts with `zerv `", as the spec says.

**Negative check.** A scratch edit to `nodejs/scripts/platform-packages.ts` renamed the darwin-arm64 package to `@wisl/zerv-darwin-arm64-broken`, so the Main package's optional dependency no longer resolved (`--version 0.0.1-rehearsal.2`). npm installed without the missing optional dependency, and then the run failed:

```
zerv-version: BinaryNotFound: No zerv binary found for darwin-arm64: install @wisl/zerv-darwin-arm64 (an optional dependency of zerv-version) or set ZERV_BIN to its path
✗ npm-rehearse         exit 1  2.5s
✓ close verdaccio      0.3s
✗ deploy  6 passed, 1 failed in 50.7s
```

The exit code was 1, `docker ps` was empty, and the edit was reverted.

**Perf.** Warm image, warm `bun` build: 34 s wall (`deploy` reports 32.7 s), well under the 3-minute budget. The image was already pulled. The first run (with `--verbose`) and the negative run took 50 s and 51 s; in the negative run `verdaccio-start` alone took 11 s.
