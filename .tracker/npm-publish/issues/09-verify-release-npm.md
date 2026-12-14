# 09: verify-release covers npm

Status: ready-for-agent

**What to build:** The `verify-release` skill checks npm alongside the other channels:

- all 9 versions and the dist-tags are present,
- an install smoke test passes in `node:24` containers on linux x64 and arm64, glibc and musl.

**Blocked by:** 08

- [ ] The skill passes against ticket 08's prerelease V.

## Comments
