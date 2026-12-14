# 09: verify-release covers npm

Status: resolved

**What to build:** The `verify-release` skill checks npm alongside the other channels:

- all 9 versions and the dist-tags are present,
- an install smoke test passes in `node:24` containers on linux x64 and arm64, glibc and musl.

**Blocked by:** 08

- [x] The skill passes against ticket 08's prerelease V.

## Comments

### 2026-12-14: skill extended and run against V 0.8.58-alpha.14571.post.41

`verify-release` gained npm checks in section 1 (9 versions, dist-tags, Main package published after the 8 Platform packages, all with `--prefer-online`) and a new section 6: an npm install in `node:24-bookworm-slim` and `node:24-alpine` on `linux/amd64` and `linux/arm64`, checking the CLI and the `versionSync` API. Ran the skill's own commands: 9/9 at V, `next` = V, `latest` = 0.0.0, Main package at 08:34:02Z after the last Platform package at 08:31:37Z. All 4 legs installed exactly the matching Platform package (`zerv-linux-x64`, `zerv-linux-x64-musl`, `zerv-linux-arm64`, `zerv-linux-arm64-musl`) and printed `1.2.3` from both the CLI and the API. The install goes in `/app`, outside the test repo: inside it the new `package.json` and `node_modules` dirty the tree and the version gained `+master.0.g<hash>`.
