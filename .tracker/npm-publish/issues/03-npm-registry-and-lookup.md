# 03: npm registry with trusted publishing, a dry run and the check-deploy lookup

Status: ready-for-agent

**What to build:** Three commands work against the real npm registry, read-only:

- `bake deploy --registry npm --dry-run --version V` prints the 9 publishes in Publish phase order, each with its dist-tag.
- `bake check-deploy --registry npm --version V` reports each of the 9 packages as present or missing at V, with a bounded retry, and exits non-zero when any is missing.
- `check-deploy` takes its version format from the registry's publisher.

The `npm` registry uploads by trusted publishing (`id-token: write`, no token). No deploy job is added yet.

**Blocked by:** 01

- [ ] Seam 1 tests cover the dry-run output and the present, missing and retry reports.
- [ ] Seam 2 render test: an npm deploy job needing the Verdaccio job renders with `id-token: write` and that `needs`.
- [ ] Live check, read-only:
    - `check-deploy --registry npm --version 0.0.0` reports `zerv-version` present and all 8 Platform packages missing, then exits 1,
    - the dry run on downloaded artifacts prints the 9 publishes,
    - `npm view zerv-version versions` is unchanged afterwards.
- [ ] Tick this ticket's entries in the spec's "bakelib_next to port".

## Comments
