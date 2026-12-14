# 08: Verify the real prerelease

Status: resolved

**What to build:** Proof that the labelled run published V correctly, and that re-running it is safe.

**Blocked by:** 07

- [x] The labelled run is green, and `deploy-npm` ran after `deploy-verdaccio`.
- [x] `npm view <each of 9>@V version` returns V.
- [x] In `npm view zerv-version time --json`, V comes after all 8 Platform packages.
- [x] `npm view zerv-version@V dist.attestations` is non-empty.
- [x] `npx -y zerv-version@V --version` prints `zerv V`, both in a `node:24` container and on the macOS host.
- [x] `zerv-version`'s `latest` dist-tag is still `0.0.0`.
- [x] "Re-run failed jobs" on `deploy-npm` is green, with 9 skips.
- [x] Record the `deploy-npm` duration.

## Comments

### 2026-12-14: first real prerelease

V = `0.8.58-alpha.14571.post.39`, CI run [49226665071](https://github.com/wislertt/zerv/actions/runs/49226665071).

- **Attempt 2** (after the `pre-release` label, "Re-run all jobs"): `check-pre-release` saw the label, `deploy-verdaccio` and `deploy-test-pypi` passed, `deploy-npm` failed on its first upload with `ENEEDAUTH`. Cause: H3 had put trusted publishers on `zerv-version` only. Nothing was uploaded. The owner added `ci.yml` and `cd.yml` publishers to the 8 Platform packages with `npm trust github`.
- **Attempt 3** ("Re-run failed jobs"): `deploy-npm` (job 151470825768) green after `deploy-verdaccio`, 07:31:51 to 07:33:51 (2m00s). `npm-publish: 9 uploaded, 0 skipped`, each with "Signed provenance statement … from GitHub Actions", the 8 Platform packages first, `zerv-version` last (07:33:07 to 07:33:49).
- All 9 serve V, with `next` = V and `latest` = `0.0.0`, and each V has `dist.attestations`. The registry served them about 3 minutes after upload.
- `npx -y zerv-version@V --version` prints `zerv 0.8.58-alpha.14571.post.39` on the macOS host, in `node:24` and in `node:24-alpine` (musl).

**Order check fails.** Uploads were in order, but npm answers each publish with `202` and processes it later. The registry's `time` for V: `zerv-version` 07:35:56, after 4 Platform packages and before the other 4 (`linux-arm64-musl` 07:36:01, `linux-x64` 07:36:07, `win32-x64` 07:36:22, `win32-arm64` 07:36:48). For about 50 seconds `zerv-version@V` was installable while some of its Platform packages were not, so an install on those platforms would hit `BinaryNotFound`. Fixing it needs a wait between the phases: publish the 8, poll until the registry serves all 8 at V, then publish the Main package. Open for the owner's decision.

Re-run (attempt 4, job 151475923112): green, `0 uploaded, 9 skipped`, npm-publish step 3.8s, job 1m21s.

### 2026-12-14: order check, ci run 49241936600 on 5bd33ca

Ticket 12's wait shipped. V 0.8.58-alpha.14571.post.41: Platform packages served from 08:28:38Z (linux-x64) to 08:31:37Z (linux-x64-musl); `zerv-version` at 08:34:02Z. Dist-tags: `next` 0.8.58-alpha.14571.post.41, `latest` 0.0.0. Every upload logged "Signed provenance statement". `npm-publish: 9 uploaded, 0 skipped` in 5m00s.
