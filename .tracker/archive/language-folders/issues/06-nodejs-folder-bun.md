# 06: The npm package lives in nodejs/ on bun

**What to build:** The npm package lives in `nodejs/`, with its tests folder named like the other languages'. bun installs and runs scripts, with a committed bun lockfile and no `package-lock.json`. Tests and the smoke test still run on Node. The Root bakebook inherits BunSpace through `bakelib_next` with `node_project_dir`, and `bake version` now also checks the npm package's version. zerv's own `bake build` keeps its behaviour where BunSpace brings a command of the same name. `bakelib_next` gains a `package.json` version source and keeps `--ignore-scripts` in CI installs when the install command changes (bug context: bakefile's "zerv-poc-findings" note). Codegen output, workflows, ignore rules, docs and the npm-publish backlog note point at `nodejs/`. Spec: `../spec.md` (user stories 2, 4, 12 to 14, 26, 31 to 33, 35).

**Blocked by:** 03 (Rust lives in rust/)

**Status:** resolved

- [x] No `package-lock.json` anywhere, and `bake lint` fails if one appears
- [x] `bake test-js` and `bake smoke-js` pass
- [x] `bake version` fails when the npm package's version differs from the crate's
- [x] A fixture Bakebook over a bun package in a subfolder generates CI installs with `--ignore-scripts`; the test fails on plain bakelib 0.0.96
- [x] No stale references to the old npm path outside the tracker archive
- [x] `bake -c lint test` and `bake codegen --check` pass

## Comments

- 2026-12-07: `git mv npm/zerv-version nodejs`, with `test/` renamed to `tests/`. `package-lock.json` is gone and `nodejs/bun.lock` is committed. Scripts run with `bun run`, tests still with `node --test`. The smoke test still packs and installs with npm, as users do. `npm pack --dry-run` lists the same 22 files with identical `dist/` sizes; only `package.json` changed (`repository.directory` and the `test` script).
- `bakelib_next/spaces/node/space.py`: `BaseNodeSpace.node_project_dir` (a ClassVar) with `_node_run`/`_node_path`, a `package.json` version source with a dry-run-aware setter, folder-aware CI cache paths and key files, and `bun update` in the folder. `BunSpace` builds its install from `_bun_install_args()` (`--cwd <dir>`) and adds `--ignore-scripts` to its own command in CI, so a subclass that changes the args keeps the flag. `_compat.BaseNodeSpaceCompat` holds copies of `_scripts`, `_run_script` and `_fail_on_stray_lockfiles` (which now also looks in folders above the package). `_swap` moved to `bakelib_next.utils.swap`. Tests: `tests/unit/bakelib_next/spaces/node/test_bun.py` (fails to collect on plain 0.0.96) and `tests/unit/test_bakefile.py` (root bakebook: the version mismatch names `package.json`; `build` is still the release build with `--target`).
- `NpmMixin` now subclasses `BunSpace`. For a consistent MRO, `ZervTestMixin` is `(RustSpace, PythonSpace, NpmMixin)` and `bakefile.py` lists `NpmMixin` just before `BunSpace`; `bake --help` is identical to before. The Node gitignore template replaced the hand-written `node_modules/` line. The `js` job in `test.yml` caches `~/.bun/install/cache` keyed on `nodejs/bun.lock`. Generated workflows did not change: none of zerv's consume the Spaces' install commands.
- Review fixes: `BunSpace._get_ci_install_commands` no longer compares against its own install string; `_skipping_lifecycle_scripts` adds `--ignore-scripts` to every `bun install`/`bun i`/`bun add` segment of each CI install command (chained `&&` commands included, never twice), so a subclass that overrides `_get_install_commands` with its own string keeps the flag. `test_keeps_ignore_scripts_when_a_subclass_overrides_the_install_commands` uses only 0.0.96 API: on plain bakelib 0.0.96 it fails at the assertion, with `bakelib_next` it passes. `bake test-js` now installs with `--ignore-scripts` when `bake_settings.ci` is set (bake's `CI` env var, which GitHub Actions sets); `CI=true bake test-js --build` and `bake smoke-js` pass with the flag.
