# 12: wait between Publish phases until npm serves them

Status: resolved

**What to build:** `npm-publish` publishes the Main package only once the registry serves all 8 Platform packages at V. Ticket 08 found npm accepts a publish with `202` and serves it 2 to 3 minutes later, out of order: `zerv-version@V` was installable for about 50 seconds while 4 Platform packages were not, so an install on those platforms skipped the optional dependency and failed with `BinaryNotFound`.

- After each phase but the last, poll `npm view <pkg>@V version --prefer-online` for the phase's packages every 10s. Stop as soon as all are served; after 600s, fail before the next phase.
- The skip-if-present lookup passes `--prefer-online`, so npm's local cache does not answer for the registry.
- A publish that fails for a version the registry then serves counts as a skip: a re-run inside the lag sees it missing and npm refuses it as already published.
- `local-npm` (Verdaccio) serves a publish at once, so the Rehearsal's first poll passes.

**Blocked by:** 08

- [x] Seam 1 tests: the Main package goes up only after every Platform package is served; a package never served fails after 600s with the Main package not attempted; a re-run racing the lag skips the refused package; every lookup passes `--prefer-online`.
- [x] Tick this ticket's entry in the spec's "bakelib_next to port".
- [x] CI green on the labelled PR; a fresh V's `npm view zerv-version time --json` puts V after all 8 Platform packages (closes ticket 08's order check).

## Comments

### 2026-12-14: ci run 49241936600 on 5bd33ca

`deploy-npm / deploy-npm` (job 151497203325) green. The 8 Platform packages uploaded in about 5s each, then the log shows "Waiting for 8 packages at 0.8.58-alpha.14571.post.41 to show on npm" and 22 polls (8 → 0 not served, about 3.7 minutes) before `zerv-version` uploaded. Platform packages served from 08:28:38Z (linux-x64) to 08:31:37Z (linux-x64-musl); `zerv-version` at 08:34:02Z. Dist-tags: `next` 0.8.58-alpha.14571.post.41, `latest` 0.0.0.
