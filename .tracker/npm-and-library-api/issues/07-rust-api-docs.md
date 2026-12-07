# 07 Rust API docs

Status: resolved
Blocked by: 01
Spec: ../spec.md

## What to build

A docs-site page for the Rust library API (adding the crate, one example per function), each example backed by a test in the docs-site examples test module, with reference comments.

## Acceptance criteria

- [x] Page published in the docs-site navigation
- [x] Every example has a matching test, and output matches exactly

## Comments

Added `docs/site/library/rust.mdx` under a new "Library API" nav group: adding the crate, options naming, one example per function plus error matching. Each example is backed by a test in `tests/integration_tests/docs/rust_api.rs` (the repo example is Docker-gated).
