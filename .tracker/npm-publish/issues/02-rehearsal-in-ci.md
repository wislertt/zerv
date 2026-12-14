# 02: Run the Rehearsal in CI on every PR and release

Status: ready-for-agent

**What to build:** Every CI run and every CD run gets a `deploy-verdaccio` job that runs ticket 01's Rehearsal. The job gets npm 11.5.1 or later from mise, not from the runner image. The workflows are regenerated, not hand-edited.

**Blocked by:** 01

- [ ] `bake lint` passes on the regenerated workflows.
- [ ] Ask the owner, then push `feat/npm-publish` and open the draft integration PR to `main` (spec, "Landing model").
- [ ] Live check on that PR's run:
    - `deploy-verdaccio` is green,
    - its log shows the ticket 01 sequence,
    - `npm --version` is 11.5.1 or later,
    - the step reports `zerv <PR version>`.
- [ ] Negative check: a throwaway commit that breaks `optionalDependencies` turns `deploy-verdaccio` red. Drop that commit afterwards.
- [ ] Perf: record the job's duration next to ticket 01's local number, and explain any gap over 2 minutes.

## Comments
