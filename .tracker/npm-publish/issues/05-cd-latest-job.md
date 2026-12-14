# 05: Wire the CD npm latest job

Status: ready-for-agent

**What to build:** Every CD release gets a `deploy-npm` job. It runs after `deploy-verdaccio` passes and publishes the release version under `latest`. It goes live only when the owner squash-merges the integration PR in ticket 10.

**Blocked by:** 02, 03

- [ ] Seam 2 render test: the CD job needs `deploy-verdaccio` and has `id-token: write`.
- [ ] `bake lint` passes on the regenerated workflow.
- [ ] Tick this ticket's entries in the spec's "bakelib_next to port".

## Comments
