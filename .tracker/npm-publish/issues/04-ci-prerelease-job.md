# 04: Wire the CI npm prerelease job

Status: ready-for-agent

**What to build:** A `pre-release`-labelled PR run gets a `deploy-npm` job. It runs after `deploy-verdaccio` passes and publishes V under `next`. An unlabelled run skips it. Nothing is published until the owner labels the PR in ticket 07.

**Blocked by:** 02, 03

- [ ] Seam 2 render test: the CI job has the label `if:`, needs `deploy-verdaccio`, and has `id-token: write`.
- [ ] On the unlabelled integration PR, `deploy-npm` shows as skipped.
- [ ] Record the version the labelled run will publish, and confirm it has no `+`. CI uses the `-dev` prerelease schema on a `feat/` branch. If it has a `+`, stop and raise it before ticket 07.
- [ ] Tick this ticket's entries in the spec's "bakelib_next to port".

## Comments
