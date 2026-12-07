# 03: Rust lives in rust/

**What to build:** The crate, with its source and integration tests, lives in `rust/`. The root Cargo manifest is a virtual workspace with `rust/` as its only member, and `Cargo.lock`, `target/` and the toolchain, rustfmt and clippy configs stay at the root. Contributors still run cargo and every `bake` command from the root, unchanged. crates.io gets only the allowlisted files: source, manifest, lockfile, README (referenced from the root) and license (a symlink to the root file, SPDX field kept). The Python tests stay where they are until 05.

This ticket also adds `bakelib_next` (Staging package, mirroring bakelib's paths) with what the Rust slice needs: a working-directory option on the base lint step helper, lockfile, `target/` and `.venv` lookup walking up to the workspace root, RustSpace's `rust_project_dir` (default `"."` keeps today's behaviour), RustSpace reading the member's manifest (no crash on a virtual root) and an inherited workspace version. Any bakelib body that has to be copied goes into one marked compatibility module. Every path reference to moved Rust files is updated: docs' and README's test-reference comments, agent instructions, reference docs, workflows, coverage and Sonar settings, pre-commit config, maturin's and codegen's view of the crate. Spec: `../spec.md` (user stories 1, 2, 5 to 9, 19 to 24, 31, 33, 36 to 39).

**Blocked by:** 02 (bakefile.py composes zerv mixins)

**Status:** ready-for-agent

- [ ] `cargo build`, `cargo test` and `cargo run -- --version` work from the root
- [ ] `cargo package --list` shows only the allowlisted files, and a check fails if anything else appears
- [ ] `bake version` agrees across the crate and the wheel
- [ ] A fixture Bakebook over a virtual Cargo workspace with a member lints, tests, reads and sets the version, and generates CI with the right cache paths and hash keys
- [ ] A Space with no project dir set behaves as before (regression test)
- [ ] `bakelib_next` tests live in the root tests folder, laid out like bakefile's bakelib unit tests
- [ ] No stale references to the old Rust paths outside the tracker archive
- [ ] `bake -c lint test` and `bake codegen --check` pass

## Comments
