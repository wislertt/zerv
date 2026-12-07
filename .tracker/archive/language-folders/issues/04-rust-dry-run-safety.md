# 04: Dry runs leave Rust state alone

**What to build:** `bake -n` changes nothing on disk for Rust: RustSpace's version setter prints the change instead of rewriting `Cargo.toml`, and the rustup update step skips deleting `~/.rustup/tmp` and `~/.rustup/downloads`. Both fixes are staged in `bakelib_next` at the paths they will have in bakelib, with tests that move across with them. Bug context: bakefile's backlog note "zerv-poc-findings", sections on RustSpace and dry run. Spec: `../spec.md` (user stories 34, 36, 37).

**Blocked by:** None (can start immediately)

**Status:** resolved

- [x] `bake -n version <v>` on a fixture crate leaves its `Cargo.toml` unchanged; the test fails on plain bakelib 0.0.96
- [x] A dry run that reaches the rustup update step leaves a fake home's rustup temp folders in place; the test fails on plain bakelib 0.0.96 and never touches the real `~/.rustup`
- [x] Without `-n`, both still behave as before
- [x] `bake -c lint test` passes

## Comments

- 2026-12-07: Created `bakelib_next`, mirroring bakelib's module paths. `bakelib_next/spaces/rust/space.py` holds the staged `RustSpace`: `run_rustup_update` and the rustup temp cleanup take `dry_run` (a dry run lists the folders it would remove), and the Space passes `ctx.dry_run` from both the setup-dev and update steps. `bakelib_next/_compat.py` is the one compatibility module: `RustSpaceCompat` carries `_set_version_in_cargo_toml` copied from bakelib 0.0.96, changed to skip the write on a dry run. Tests are in `tests/unit/bakelib_next/spaces/rust/test_rust.py` (bakefile's `tests/unit/bakelib/spaces/rust/` layout), with an autouse fake home in `tests/unit/conftest.py`; the three dry-run tests failed on plain 0.0.96. `bakefile.py` imports `RustSpace` from `bakelib_next`, `test-python` also runs `tests/unit`, and deptry skips `bakelib_next` as it does `bakefile.py`.
- 2026-12-07: Dry-run parity for every CI and release command. `bake -n publish` (crates, pypi, test-pypi, any `--target`), `bake -n build`, `bake -n version` and `bake -n codegen --check` now change nothing on disk; each prints what it would remove or write. Staged in `bakelib_next`: `spaces/python/pypi.py` and `spaces/rust/crates.py` wrap the publishers' `_pre_publish_setup` so a dry run keeps `dist` and `target/package`, with the shared `echo_would_remove` in `spaces/lib/publisher.py` (`.gitignore` re-includes that `lib/` folder); their tests in `tests/unit/bakelib_next/spaces/{python/test_pypi,rust/test_crates}.py` failed on plain 0.0.96. zerv-only fixes in `scripts/mixins/`: `wheel.py` uses the staged publishers, keeps `python/src/*.data` and `dist` on a dry run, and skips the glibc check and binary extraction, which read a wheel a dry run never built; `codegen.py` writes no generated files on a dry run (it used to crash parsing the empty `describe-args` output). Tests in `tests/unit/scripts/mixins/test_{wheel,codegen}.py` use fixture projects; `tests/unit/conftest.py` swaps the system keyring for an in-memory cache, since publish caches its token there even on a dry run. The Python and Node version setters were already dry-run safe; `tests/unit/test_bakefile.py` now guards all three manifests. Also made `libc` optional behind `test-utils` so `cargo build` is warning-free.
