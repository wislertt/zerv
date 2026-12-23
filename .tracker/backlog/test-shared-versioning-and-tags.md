# Test shared-zerv-versioning and shared-create-tags

Status: needs-triage

Other repos call `.github/workflows/shared-zerv-versioning.yml` and `shared-create-tags.yml`, and neither has a `test-shared-*.yml`. A wrong version or tag from them reaches every caller's release.

- `shared-zerv-versioning.yml` runs in `ci.yml` and `cd.yml`, but nothing checks its `versions` output. `overridden_tag_version`, `branch_rules` and custom `output_formats`, `output_templates` and `custom_outputs` are never run. With `overridden_tag_version` set, a test could compare against fixed versions.
- `shared-create-tags.yml` force-pushes tags. It runs only on a release candidate and after a release. It has no input for another repo, so a test that keeps zerv's own tags clean would call it from `wislertt/zerv-sandbox`, as `test-shared-lock-contract.yml` does for the lock.

A new test goes in `test-shared.yml` and in `.agents/skills/verify-zerv/features/shared-workflows.md`.
