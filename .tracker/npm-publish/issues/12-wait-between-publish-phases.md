# 12: wait between Publish phases until npm serves them

Status: open

**What to build:** `npm-publish` publishes the Main package only once the registry serves all 8 Platform packages at V. Ticket 08 found npm accepts a publish with `202` and serves it 2 to 3 minutes later, out of order: `zerv-version@V` was installable for about 50 seconds while 4 Platform packages were not, so an install on those platforms skipped the optional dependency and failed with `BinaryNotFound`.

- After each phase but the last, poll `npm view <pkg>@V version --prefer-online` for the phase's packages every 10s. Stop as soon as all are served; after 600s, fail before the next phase.
- The skip-if-present lookup passes `--prefer-online`, so npm's local cache does not answer for the registry.
- A publish that fails for a version the registry then serves counts as a skip: a re-run inside the lag sees it missing and npm refuses it as already published.
- `local-npm` (Verdaccio) serves a publish at once, so the Rehearsal's first poll passes.

**Blocked by:** 08

- [x] Seam 1 tests: the Main package goes up only after every Platform package is served; a package never served fails after 600s with the Main package not attempted; a re-run racing the lag skips the refused package; every lookup passes `--prefer-online`.
- [x] Tick this ticket's entry in the spec's "bakelib_next to port".
- [ ] CI green on the labelled PR; a fresh V's `npm view zerv-version time --json` puts V after all 8 Platform packages (closes ticket 08's order check).
