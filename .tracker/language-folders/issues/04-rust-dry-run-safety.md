# 04: Dry runs leave Rust state alone

**What to build:** `bake -n` changes nothing on disk for Rust: RustSpace's version setter prints the change instead of rewriting `Cargo.toml`, and the rustup update step skips deleting `~/.rustup/tmp` and `~/.rustup/downloads`. Both fixes are staged in `bakelib_next` at the paths they will have in bakelib, with tests that move across with them. Bug context: bakefile's backlog note "zerv-poc-findings", sections on RustSpace and dry run. Spec: `../spec.md` (user stories 34, 36, 37).

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] `bake -n version <v>` on a fixture crate leaves its `Cargo.toml` unchanged; the test fails on plain bakelib 0.0.96
- [ ] A dry run that reaches the rustup update step leaves a fake home's rustup temp folders in place; the test fails on plain bakelib 0.0.96 and never touches the real `~/.rustup`
- [ ] Without `-n`, both still behave as before
- [ ] `bake -c lint test` passes

## Comments
