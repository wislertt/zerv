# 11: Verify the first latest release and archive the feature

Status: ready-for-agent

**What to build:** Proof that the first CD release meets the spec's "Done when". Then close out the feature on `main`.

**Blocked by:** 10

- [ ] On the first CD run that cuts a release, run ticket 08's checks against `zerv-version@latest`, plus `npm view zerv-version dist-tags`.
- [ ] `verify-release` passes against the release.
- [ ] Every entry in the spec's "bakelib_next to port" is ticked.
- [ ] With the owner's go, resolve the remaining tickets and move `.tracker/npm-publish/` to `.tracker/archive/npm-publish/` in one status commit.

## Comments
