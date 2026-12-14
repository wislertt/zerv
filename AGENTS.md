# AGENTS.md

This file provides guidance to Claude Code when working with code in this repository.

## Project Overview

Zerv is a dynamic versioning CLI tool written in Rust that generates versions for any commit from git and other version control systems. It supports multiple version formats (SemVer, PEP440, CalVer) and is designed for CI/CD builds.

The crate lives in `rust/` (`rust/src/`, `rust/tests/`); the root `Cargo.toml` is a virtual workspace, and `Cargo.lock`, `target/` and the toolchain, rustfmt and clippy configs stay at the root. Run cargo and `bake` from the root.

The npm package lives in `nodejs/` (`nodejs/src/`, `nodejs/tests/`). bun installs and runs its scripts (`nodejs/bun.lock`; `bake lint` fails on a `package-lock.json`); its tests run on Node. Run its tests with `bake test --no-tiers --include cargo-build --include bun-install --include npm-package` and `bake smoke-js` from the root.

---

## 🎯 Critical Rules (Quick Reference)

**MANDATORY - These rules must ALWAYS be followed:**

1. ✅ **Use constants** instead of bare strings (fields, formats, sources, schemas) → Use `crate::utils::constants::*`
    - **For environment variables**: Use `crate::config::EnvVars::*` (e.g., `EnvVars::PAGER`, `EnvVars::RUST_LOG`)
2. ✅ **Use `ZervError`** for custom errors and `io::Error::other()` for IO errors
3. ✅ **Use `get_git_impl()`** for environment-aware Git operations
4. ✅ **Use `should_run_docker_tests()`** for Docker-dependent tests
5. ✅ **Never reuse Git implementations** across different directories
6. ✅ **Include detailed error context** in all error messages
7. ✅ **NO useless comments** - only comment when code cannot explain itself
8. ✅ **Check existing utilities** in `rust/src/test_utils/` before creating new ones
9. ✅ **Place `use` statements at top of file/module** - never inside functions
10. ✅ **Use `mod` blocks for test organization** - not comment dividers
11. ✅ **Use `bake test` for testing** - never create ad-hoc Git repositories or manual test scripts

**NEVER do these:**

1. ❌ Use bare string literals for field/format/source names
2. ❌ Use `unwrap()` or `expect()` in production code
3. ❌ Add comments that just repeat function names or restate code
4. ❌ Create Git fixtures without proper isolation
5. ❌ Skip Docker test gating for Docker-dependent tests
6. ❌ Write generic error messages without context
7. ❌ Duplicate code instead of using existing utilities
8. ❌ Place `use` statements inside functions (except rare naming conflict cases)
9. ❌ Use comment dividers for test grouping (use `mod` blocks instead)
10. ❌ Create manual test scripts or ad-hoc Git repositories for testing

---

## 📖 Essential Commands & Workflows

@docs/reference/workflows/commands.md

**Coverage**: `bake test` generates `coverage/` (lcov.info, HTML, cobertura). For programmatic analysis recipes (uncovered-line extraction, per-file %), read `docs/reference/workflows/coverage.md`.

---

## 🏗️ Architecture

### Pipeline Overview

```
Input → VCS Detection → Version Parsing → Transformation → Format Output
```

**Detailed architecture docs** (read when working on pipeline internals, module layout, or CLI structure): `docs/reference/architecture/{pipeline,modules,cli}.md`

---

## 🚨 Code Standards

### Quick Reference

- **Comments**: Only when code can't explain itself
- **Imports**: Always at top of file/module
- **Test organization**: Use `mod` blocks, not comment dividers
- **Line length**: Max 100 chars (rustfmt), use `format!()` for long strings

**Detailed standards** (read when writing/reviewing code of that kind): `docs/reference/standards/{code-style,error-handling,logging,constants}.md`. Logging key rules: `tracing` macros only (`error!/warn!/info!/debug!`), stderr only, no logs in hot loops, use `test_*!` macros in tests.

---

## 📝 Documentation Standards

### Test-Driven Documentation

**MANDATORY - All code examples in documentation must have corresponding tests**

1. ✅ **Every code example** in README.md and other docs must be backed by tests
2. ✅ **Add reference comments**: `<!-- Corresponding test: path/to/test.rs:test_function -->`
3. ✅ **Exact matching**: Documentation examples must exactly match test output
4. ✅ **Realistic values**: Use actual commit hashes, not `{hex}` placeholders
5. ✅ **Coordinated updates**: Update tests first, then documentation to match

### Reference Comment Format

```html
<!-- Corresponding test: rust/tests/integration_tests/flow/docs/quick_start.rs:test_quick_start_documentation_examples -->
```

**Detailed docs-maintenance guidelines** (read before large docs edits or releases): `docs/reference/documentation-maintenance.md`

---

## 🧪 Testing Standards

### Quick Reference

- **Environment variables**: `ZERV_TEST_NATIVE_GIT`, `ZERV_TEST_DOCKER`
- **Git operations**: Always use `get_git_impl()`
- **Docker tests**: Always use `should_run_docker_tests()` gating
- **CRITICAL**: For Git-related tests, **ALWAYS use `ZERV_TEST_NATIVE_GIT=false ZERV_TEST_DOCKER=true`**
- **Integration tests**: Prefer `TestCommand::run_with_stdin()` (90% of cases)
- **Docs-site examples**: Tests for `.mdx` page examples live in `rust/tests/integration_tests/docs/`; README-ported examples keep their existing `flow/docs/`, `version/docs/` tests

### Test Cadence (avoid slow full runs)

- **Small/iterative change** → run **only the related test**, not the whole suite. Target the specific test or module:
    - Unit: `cargo +nightly test --lib <module_or_name>`
    - Integration: `cargo +nightly test --test integration -- <filter>` (e.g. `-- config_file`)
    - Add `ZERV_TEST_NATIVE_GIT=false ZERV_TEST_DOCKER=true` only when the test touches Git data.
- **Full `bake -c lint test`** → run **once per milestone** (phase done, feature complete) or as a **single end-of-task check** before handoff/commit, not after every edit. It is slow; do not re-run it for trivial changes.
- **Never re-run the full suite to recover truncated output.** Capture it once to a log + exit code in the same invocation: `bake -c lint test > /tmp/zerv_bake.log 2>&1; echo "EXIT=$?"`, then `grep` the **same** log or read `$?` for the result. Piping through `tail`/`head` drops the summary lines and tempts a wasteful second run — if output is truncated, grep the log you already have. Do NOT invoke `bake` a second time for the same check.
- Lint steps (`cargo +nightly fmt --check`, `cargo +nightly clippy -- -D warnings`) only need re-checking when production code changes, not test-only edits.

**Detailed testing patterns** (read before writing new test suites): `docs/reference/testing/{overview,unit-tests,integration-tests}.md` — rstest fixtures/`#[case]` parameterization, `TestCommand::run_with_stdin()` default pattern, builder only for failure/stderr/multi-assert tests.

---

## 🚀 CI/CD

Workflow details (release pipeline, semantic-release): `docs/reference/workflows/cicd.md`

---

## 🛠️ Using Claude Code Features

### When to Use What

**Agents** (Complex, multi-step exploration):

- Codebase exploration: "How does version bumping work across the codebase?"
- Large refactoring: "Migrate all tests to use environment-aware pattern"
- Research tasks: "Find all API endpoints and document them"
- Use for: Open-ended tasks requiring autonomous decision-making

**Direct Questions** (Fastest for simple tasks):

- "Review this function for bugs"
- "Explain how this works"
- "Fix the error in this code"
- Use for: Quick reviews, explanations, single-file changes

**Rule of thumb**:

1. Try direct question first (fastest)
2. Use agent only for complex multi-file exploration/refactoring

---

## Agent skills

### Issue tracker

Local markdown under `.tracker/` (committed), never `.scratch/`; GitHub Issues on `wislertt/zerv` only when I ask for it. See `docs/agents/issue-tracker.md`.

### Triage labels

Default vocabulary (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See `docs/agents/triage-labels.md`.

### Domain docs

Single-context. See `docs/agents/domain.md`.
