# 08: Verify the real prerelease

Status: ready-for-agent

**What to build:** Proof that the labelled run published V correctly, and that re-running it is safe.

**Blocked by:** 07

- [ ] The labelled run is green, and `deploy-npm` ran after `deploy-verdaccio`.
- [ ] `npm view <each of 9>@V version` returns V.
- [ ] In `npm view zerv-version time --json`, V comes after all 8 Platform packages.
- [ ] `npm view zerv-version@V dist.attestations` is non-empty.
- [ ] `npx -y zerv-version@V --version` prints `zerv V`, both in a `node:24` container and on the macOS host.
- [ ] `zerv-version`'s `latest` dist-tag is still `0.0.0`.
- [ ] "Re-run failed jobs" on `deploy-npm` is green, with 9 skips.
- [ ] Record the `deploy-npm` duration.

## Comments
