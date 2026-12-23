# `bake build --version` leaves the built version in `Cargo.lock`

Status: needs-triage

`bake build --version 9.9.9` sets the version in `rust/Cargo.toml` and puts `0.0.0` back at the end, but `Cargo.lock` keeps `9.9.9` for the `zerv` package. The tree is left dirty, so the version can slip into a commit, and `cargo --locked` fails until a plain cargo run repairs the lock. Reproduced in a fresh clone on 2026-12-23 with bakefile 0.0.136.

- Cause: cargo writes the version into `Cargo.lock` during the build. bakelib's `RustSpace._set_version` restores only `Cargo.toml`.
- Proposal: fix it in bakelib, where setting the version back also updates the workspace package in `Cargo.lock`. Not tried.
- To check: after `bake build --version 9.9.9`, `git status --short` prints nothing. The build needs `bun install` in `nodejs/` first.
