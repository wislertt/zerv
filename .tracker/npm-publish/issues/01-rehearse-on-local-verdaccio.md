# 01: Rehearse the npm release on a local Verdaccio

Status: ready-for-agent

**What to build:** A maintainer runs `bake deploy --registry verdaccio --version V` against downloaded CI artifacts, and the whole npm release is rehearsed on a throwaway Test registry. The steps run in this order:

1. Pack the 9 tarballs.
2. Start Verdaccio from its pinned digest.
3. Publish part of the first Publish phase, which stages a partial failure.
4. Publish every phase, then every phase again.
5. Install `zerv-version@V` and run `zerv --version`.
6. Remove the container, even after a failed step.

Only the `verdaccio` registry exists after this ticket, and no workflows change. See the spec's "Data shape" and "Where code goes".

**Blocked by:** None (can start immediately)

- [ ] Unit tests at seam 1 (a test Bakebook with `FakeNpm`) cover:
    - the phase order,
    - skip-if-present (3 present, 6 uploaded),
    - the dist-tag rule,
    - the `+` refusal,
    - container removal after a failed step,
    - the `--plan` output.
- [ ] Live check on artifacts from the latest green CI run, with `--version 0.0.1-rehearsal.1`:
    - the log shows 3 uploads, then 6 uploads and 3 skips, then 9 skips, then `zerv 0.0.1-rehearsal.1`,
    - the exit code is 0,
    - `docker ps` is empty afterwards.
- [ ] Negative check: break one Platform package name in a scratch edit, confirm the install-and-run step exits non-zero, then revert.
- [ ] Perf: record the Rehearsal wall time on a warm image. It fails if over 3 minutes.
- [ ] Tick this ticket's entries in the spec's "bakelib_next to port".

## Comments
