<!-- managed by bakefile; run `bake mc view <path>` to see what you may edit -->

# AGENTS.md

Zerv is a dynamic versioning CLI in Rust that generates a version for any commit from git (SemVer, PEP440, CalVer), shipped as a crate, a Python wheel and an npm package. The crate lives in `rust/`, but the root `Cargo.toml` is a virtual workspace, so run cargo and `bake` from the root. The npm package in `nodejs/` installs and runs its scripts with bun, and its tests run on Node.

## Commands

- Quick automated checks (before you commit): `bake lint`.
- Automated checks (before you open a pull request): `bake lint --all-tiers`, then `bake test`.
- Read `CONTRIBUTING.md` before running any other command.

## Read before

- Read `CODING_STANDARDS.md` before writing code or reviewing a diff.
- Read `docs/agents/steering.md` before editing a Steering file.

- Read `docs/reference/architecture/pipeline.md`, `docs/reference/architecture/modules.md` and `docs/reference/architecture/cli.md` before changing the pipeline, the module layout or the CLI.
- Read `docs/reference/standards/code-style.md`, `docs/reference/standards/error-handling.md`, `docs/reference/standards/logging.md` and `docs/reference/standards/constants.md` before writing or reviewing Rust code.
- Read `docs/reference/testing/overview.md`, `docs/reference/testing/unit-tests.md` and `docs/reference/testing/integration-tests.md` before writing a new test suite.
- Read `docs/reference/documentation-maintenance.md` before a large docs edit or a release.

## Rules

- Use `crate::utils::constants::*` for field, format, source and schema names, and `crate::config::EnvVars::*` for environment variables, never bare strings.
- Return `ZervError` for custom errors and `io::Error::other()` for IO errors, with detailed context in every message; never call `unwrap()` or `expect()` in production code.
- Get Git through `get_git_impl()`, one per directory, never reused across directories.
- Gate Docker-dependent tests with `should_run_docker_tests()`, and run Git-related tests with `ZERV_TEST_NATIVE_GIT=false ZERV_TEST_DOCKER=true`.
- Check `rust/src/test_utils/` before writing a test helper; test through `bake test` and isolated fixtures, never an ad-hoc Git repo or test script.
- Put `use` statements at the top of the file or module, and group tests in `mod` blocks, not comment dividers.
- During work, run only the related test: `cargo +nightly test --lib <name>` or `cargo +nightly test --test integration -- <filter>`.
- Run `bake -c lint test` once per milestone, captured as `bake -c lint test > /tmp/zerv_bake.log 2>&1; echo "EXIT=$?"`, and grep that log instead of running it again.
- Back every code example in `README.md` and the docs with a test whose output it matches exactly, marked `<!-- Corresponding test: <path>:<test_fn> -->`; tests for `.mdx` examples go in `rust/tests/integration_tests/docs/`.
- Use GitHub Issues on `wislertt/zerv` only when the maintainer asks for one.

## Agent skills

- **Issue tracker**: markdown files in `.tracker/` (committed), not `.scratch/`. Read `docs/agents/issue-tracker.md` before reading or writing a spec or ticket.
- **Triage labels**: canonical names, unchanged. Read `docs/agents/triage-labels.md` before labelling a ticket.
- **Domain docs**: multi-context. Read `docs/agents/domain.md` before naming a new class, command, option or step, or exploring code.
- **Debrief**: write one after every Implement, Automated review and review-fix run, and every follow-up session that changes code on a spec's branch, before opening a PR or resolving a ticket. Read `docs/agents/debrief.md` before writing it.
- **Retro**: read "Running a retro" in `docs/agents/steering.md` before a retro; it replaces a skill's own retro steps.
