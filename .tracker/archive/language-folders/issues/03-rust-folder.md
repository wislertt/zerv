# 03: Rust lives in rust/

**What to build:** The crate, with its source and integration tests, lives in `rust/`. The root Cargo manifest is a virtual workspace with `rust/` as its only member, and `Cargo.lock`, `target/` and the toolchain, rustfmt and clippy configs stay at the root. Contributors still run cargo and every `bake` command from the root, unchanged. crates.io gets only the allowlisted files: source, manifest, lockfile, README (referenced from the root) and license (a symlink to the root file, SPDX field kept). The Python tests stay where they are until 05.

This ticket also adds `bakelib_next` (Staging package, mirroring bakelib's paths) with what the Rust slice needs: a working-directory option on the base lint step helper, lockfile, `target/` and `.venv` lookup walking up to the workspace root, RustSpace's `rust_project_dir` (default `"."` keeps today's behaviour), RustSpace reading the member's manifest (no crash on a virtual root) and an inherited workspace version. Any bakelib body that has to be copied goes into one marked compatibility module. Every path reference to moved Rust files is updated: docs' and README's test-reference comments, agent instructions, reference docs, workflows, coverage and Sonar settings, pre-commit config, maturin's and codegen's view of the crate. Spec: `../spec.md` (user stories 1, 2, 5 to 9, 19 to 24, 31, 33, 36 to 39).

**Blocked by:** 02 (bakefile.py composes zerv mixins)

**Status:** resolved

- [x] `cargo build`, `cargo test` and `cargo run -- --version` work from the root
- [x] `cargo package --list` shows only the allowlisted files, and a check fails if anything else appears
- [x] `bake version` agrees across the crate and the wheel
- [x] A fixture Bakebook over a virtual Cargo workspace with a member lints, tests, reads and sets the version, and generates CI with the right cache paths and hash keys
- [x] A Space with no project dir set behaves as before (regression test)
- [x] `bakelib_next` tests live in the root tests folder, laid out like bakefile's bakelib unit tests
- [x] No stale references to the old Rust paths outside the tracker archive
- [x] `bake -c lint test` and `bake codegen --check` pass

## Comments

- 2026-12-07: The crate is in `rust/` (`git mv` of `src/`, `tests/integration_tests/`, `tests/integration.rs`, `Cargo.toml`); the root `Cargo.toml` is a virtual workspace (`members = ["rust"]`). `rust/Cargo.toml` keeps the version (not inherited), `readme = "../README.md"`, `rust/LICENSE` is a symlink, and `include` is the allowlist. The `crate-files` lint step (`scripts/mixins/crate.py`, `CrateMixin`) runs `cargo package --list` in `rust/` and fails on anything else. Integration tests now spawn `env!("CARGO_BIN_EXE_zerv")` (the old `CARGO_MANIFEST_DIR/target` lookup would fall back to `cargo run` per test), and the docs-table test reads `CARGO_MANIFEST_DIR/../docs/...`. Integration tests run with cwd `rust/`. maturin finds the crate through `manifest-path = "rust/Cargo.toml"` in the root `pyproject.toml`; the sdist builds a wheel. `cargo publish --dry-run` and `cargo tarpaulin --features test-utils` work from the root as before; tarpaulin's excludes and codecov/sonar now name `rust/`.
- `bakelib_next` additions: `spaces/base/_lint.py` (`_LintSpace._command_lint_step(..., cwd=)`), `utils/project_dir.py` (`in_project_dir`, `project_cwd`, `find_up` for lockfile, `target/`, `.venv`), and `RustSpace.rust_project_dir` (a `ClassVar`, like bakelib's other Space settings, so a bakebook sets it without an annotation) with `_rust_run`, member-manifest reads, inherited `version.workspace = true` read and written in the workspace root's `[workspace.package]`, lint/`cargo update` in the folder, and CI cache path/key found by walking up. The copied version setter in `_compat.py` now writes whichever manifest holds the version. Tests: `tests/unit/bakelib_next/{spaces/base,spaces/rust,utils}/`, plus `tests/unit/scripts/mixins/test_crate.py`. bakelib's RustSpace has no `test` command, so the fixture covers lint, update, version and CI hooks; zerv's `test-rust` still runs tarpaulin from the root.
- For 05/06: `python_project_dir`/`node_project_dir` can reuse `bakelib_next.utils` and the `cwd=` lint helper. `tests/` now holds only `__init__.py`, `python/` and `unit/`; `sonar.tests` lists `rust/tests,tests` until the Python tests move. The `uv run` warning about `VIRTUAL_ENV` pointing at the main checkout's `.venv` is harmless noise in worktrees.
- `vcs::tests::test_find_vcs_root_relative_paths` resolved a bare `..` against the test's cwd; with cwd now `rust/`, `..` is the repo root, so the test now builds its `..` paths inside temp dirs.
- Review fix: `tests/unit/test_bakefile.py::TestLint` checks that the root bakebook's lint runs the `crate-files` step (`cargo package --list` in `rust/`). The `runs` fixture is now shared from `tests/unit/conftest.py`.
