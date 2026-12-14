# 11: Verify the first latest release and archive the feature

Status: resolved

**What to build:** Proof that the first CD release meets the spec's "Done when". Then close out the feature on `main`.

**Blocked by:** 10

- [x] On the first CD run that cuts a release, run ticket 08's checks against `zerv-version@latest`, plus `npm view zerv-version dist-tags`.
- [x] `verify-release` passes against the release.
- [x] Every entry in the spec's "bakelib_next to port" is ticked.
- [x] With the owner's go, resolve the remaining tickets and move `.tracker/npm-publish/` to `.tracker/archive/npm-publish/` in one status commit.

## Comments

### 2026-12-14: v0.8.58, the first `latest` release

- **npm:** all 9 packages at `0.8.58`. Dist-tags `latest: 0.8.58`, `next: 0.8.58-alpha.14571.post.45`. The Main package published at 10:07:33Z, after every Platform package (10:02:53Z to 10:05:18Z).
- **npm install:** `node:24-bookworm-slim` and `node:24-alpine`, each on linux/amd64 and linux/arm64. Each got exactly its matching Platform package, and both `zerv version` and `versionSync()` print `1.2.3`.
- **verify-release, other channels:** GH release 8/8 assets, PyPI 9/9 files, gnu binaries at max `GLIBC_2.17`, musl binaries static, install.sh on alpine, rocky9 and amazonlinux:2 and pip on bookworm and alpine all print `1.2.3`.
- **Not npm, and outside this spec:** crates.io stayed at 0.8.57 and the binstall dry-run found no 0.8.58. `deploy-github-release` failed at `check-deploy` ("Invalid registry: 'github-release'": `check_deploy` asks for a publisher, which `github-release` lacks), and `deploy-crates` needs that job. The fix is on branch `fix/check-deploy-github-release`; its release goes to crates.io, which skips 0.8.58.
- **During the release:** the npm `check-deploy` first gave up after 30s while npm still hid `zerv-version@0.8.58` (published about 4 minutes after upload). It now polls for up to 600s (`9b771ce`, part of the merge).
- **Ported list:** every entry ticked; the `check-deploy` entry is reworded for the 600s poll.
- **Archive:** the owner gave the go; every ticket is resolved and this folder moves to `.tracker/archive/npm-publish/`.
