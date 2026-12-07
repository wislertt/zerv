# 06: The npm package lives in nodejs/ on bun

**What to build:** The npm package lives in `nodejs/`, with its tests folder named like the other languages'. bun installs and runs scripts, with a committed bun lockfile and no `package-lock.json`. Tests and the smoke test still run on Node. The Root bakebook inherits BunSpace through `bakelib_next` with `node_project_dir`, and `bake version` now also checks the npm package's version. zerv's own `bake build` keeps its behaviour where BunSpace brings a command of the same name. `bakelib_next` gains a `package.json` version source and keeps `--ignore-scripts` in CI installs when the install command changes (bug context: bakefile's "zerv-poc-findings" note). Codegen output, workflows, ignore rules, docs and the npm-publish backlog note point at `nodejs/`. Spec: `../spec.md` (user stories 2, 4, 12 to 14, 26, 31 to 33, 35).

**Blocked by:** 03 (Rust lives in rust/)

**Status:** ready-for-agent

- [ ] No `package-lock.json` anywhere, and `bake lint` fails if one appears
- [ ] `bake test-js` and `bake smoke-js` pass
- [ ] `bake version` fails when the npm package's version differs from the crate's
- [ ] A fixture Bakebook over a bun package in a subfolder generates CI installs with `--ignore-scripts`; the test fails on plain bakelib 0.0.96
- [ ] No stale references to the old npm path outside the tracker archive
- [ ] `bake -c lint test` and `bake codegen --check` pass

## Comments
