# 10: Owner sitting 2: merge and release

Status: resolved

**What to do:**

1. **One-publisher path only:** add the trusted publisher for `cd.yml` to all 9 packages, with the same fields as ticket 07's H3. Merge within 2 days.
2. Squash-merge the integration PR into `main`. The next CD release publishes npm `latest`.

**Blocked by:** 05, 06, 08, 09

- [x] The integration PR is squash-merged.

## Comments

### 2026-12-14: merged

The integration PR was squash-merged to `main` as `e87a0b9`, and CD released it as v0.8.58.
