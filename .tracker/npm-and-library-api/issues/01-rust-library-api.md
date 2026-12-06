# 01 Rust library API

Status: ready-for-agent
Blocked by: none
Spec: ../spec.md

## What to build

Root functions `zerv::version`, `zerv::flow`, `zerv::check`, `zerv::render`, each taking a plain options struct with public fields and `Default`, returning `Result<String, ZervError>`. Move the CLI subcommands onto these functions so the CLI and the library share one code path. Mark every currently public module `#[doc(hidden)]`. Field names follow the Python keyword names (`repo_path`, `stdin`, …).

## Acceptance criteria

- [ ] The four functions and their option structs are public at the crate root and documented, with examples using `..Default::default()`
- [ ] CLI subcommands call the library functions, and the existing integration suite passes unchanged
- [ ] Internal modules are `#[doc(hidden)]` and still compile for outside users
- [ ] New integration-test module (seam B): for each function, a few cases checking the library gives the same string or error as the CLI with the same options
- [ ] `bake -c lint test` passes

## Comments
