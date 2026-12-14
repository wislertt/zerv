# 13: name the Test registry `local-npm`, share one npm upload, drop the Rehearsal gate

Status: open

**What to build:**

- The Test registry `verdaccio` is renamed `local-npm`: `bake deploy --registry local-npm`, job `deploy-local-npm`. A role name reads clearer than the tool's; Verdaccio stays the name of the code that runs the container.
- The npm upload moves to a reusable workflow, `deploy-npm.yml`, called from `ci.yml` and `cd.yml` like `deploy-crates.yml`. npm trusted publishing checks only the calling workflow, so the 18 trust configs stay valid. `local-npm` stays inline, like `test-pypi`.
- `deploy-npm` no longer needs the Rehearsal job, like `deploy-pypi` and `deploy-test-pypi`. The PR branching strategy is the gate; the Rehearsal still runs on every CI and CD run. Spec story 12 and the glossary's Rehearsal entry change to match.

**Blocked by:** none

- [x] Seam 1 and Seam 2 tests use `local-npm`; render tests check `deploy-npm` calls `deploy-npm.yml`, keeps `id-token: write` and the label `if:`, and does not need `deploy-local-npm`.
- [x] `uv run bake mc sync` regenerated `ci.yml`, `cd.yml` and `deploy-npm.yml`; `bake lint` passes.
- [x] Spec and glossary updated; tick this ticket's entry in the spec's "bakelib_next to port".
- [ ] CI on the labelled PR: `deploy-local-npm` green, and `deploy-npm / deploy-npm` publishes by trusted publishing from the reusable workflow, starting without waiting for the Rehearsal.
