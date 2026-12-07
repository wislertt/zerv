# 01 Rust library API

Status: resolved
Blocked by: none
Spec: ../spec.md

## What to build

Root functions `zerv::version`, `zerv::flow`, `zerv::check`, `zerv::render`, each taking a plain options struct with public fields and `Default`, returning `Result<String, ZervError>`. Move the CLI subcommands onto these functions so the CLI and the library share one code path. Mark every currently public module `#[doc(hidden)]`. Field names follow the Python keyword names (`repo_path`, `stdin`, …).

## Acceptance criteria

- [x] The four functions and their option structs are public at the crate root and documented, with examples using `..Default::default()`
- [x] CLI subcommands call the library functions, and the existing integration suite passes unchanged
- [x] Internal modules are `#[doc(hidden)]` and still compile for outside users
- [x] New integration-test module (seam B): for each function, a few cases checking the library gives the same string or error as the CLI with the same options
- [x] `bake -c lint test` passes

## Comments

- 2026-12-06: Done in `src/api.rs`, re-exported at the root with `zerv::ZervError`. Each function turns its options into CLI arguments (long flags looked up from clap by arg id), parses them with the CLI's own `Cli` command and calls `api::run_command`, which the CLI's `run_with_args` also calls. So parsing, defaults, config-file merge and pipelines are one path. Clap parse errors in the library become `ZervError::InvalidArgument`. Rust omits `verbose` (callers set up `tracing`) and adds `config_file` to `version` and `flow`; repeatable flags are `Vec<String>`, numeric overrides `Option<u32>` (no template strings). Seam B tests are in `tests/integration_tests/library_api/`.
