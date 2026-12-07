# npm package and library APIs (Rust, Python, JS/TS)

Status: ready-for-agent

## Problem Statement

zerv users can install the CLI from crates.io, GitHub releases, cargo-binstall and PyPI (`zerv-version`), and Python users get a typed API. JavaScript and TypeScript users have neither: they cannot `npm install` the CLI, and they have no typed API to get a version from a build script or a config file.

Rust users have no real library API either. Every module of the crate is public, but using it means filling in the CLI's clap argument structs and calling pipeline functions written for the CLI. That is internal code leaking out, not an interface.

The Python API is written by hand, so it falls behind the CLI. Today it rejects `source="none"`, which the CLI accepts (bakefile needs a `ty: ignore` to use it), and it has no `config_file` option. Its errors are a plain `RuntimeError` whose message is the CLI's stderr, so callers such as bakefile detect specific failures ("No version tags are reachable from HEAD", "Not in a git repository") by searching the message text. That check breaks silently if anyone rewords a message.

In a repo with no tags yet, zerv stops with `NoTagsFound`. That is deliberate and documented, but there is no opt-in way to count from a starting version instead. So bakefile catches the error, runs git itself for distance, branch, hash and dirty state, and calls `flow` with `source="none"`. Every caller who wants this would have to repeat it.

## Solution

- A curated Rust library API at the crate root: `version`, `flow`, `check` and `render`, each taking an options struct and returning the rendered string or a `ZervError`. The CLI becomes a thin layer over it.
- The wrapper option types are generated from the CLI's own definition, so Python, TypeScript and the CLI cannot fall apart again. Existing Python names stay.
- Typed errors in every wrapper: a `ZervError` with a stable `kind`, the name of the Rust error variant.
- An npm package, `zerv-version`, which installs the `zerv` CLI through per-platform packages and offers a typed JS/TS API that matches the Python one, in async and sync forms.
- A `--fallback-tag-version` option on `flow` and `version`: when git finds no tag, count from the given version instead of failing. The default stays an error.
- Publishing to npm comes later, after bakefile's stepped publish lands (see bakefile's `.tracker/backlog/stepped-publish.md`). Until then the npm package is built and tested in CI but not published. Publishing is tracked in `.tracker/backlog/npm-publish.md`.

## User Stories

1. As a JS developer, I want to `npm install zerv-version`, so that I get the `zerv` CLI without installing Rust or Python.
2. As a JS developer, I want `npx zerv-version flow`, so that I can run zerv once without installing it globally.
3. As a JS developer, I want the installed command to be `zerv`, so that commands from the docs work exactly as written.
4. As a JS developer, I want npm to install only the binary for my platform, so that installs are small and fast.
5. As a JS developer behind a proxy or using `--ignore-scripts`, I want installs that do not download anything in a postinstall script, so that installation works in locked-down CI.
6. As a TS developer, I want `version()`, `flow()`, `check()` and `render()` with typed options, so that the compiler catches invalid options.
7. As a TS developer, I want options in camelCase (`repoPath`, `outputFormat`), so that the API feels native in JS.
8. As a TS developer, I want string-union types for schemas, formats, sources and bump types, so that my editor completes valid values.
9. As a JS developer writing `vite.config` or `next.config`, I want `flowSync()` and the other `*Sync` functions, so that I can get a version where top-level await is awkward.
10. As a JS developer writing async build scripts, I want the default functions to return Promises, so that they do not block the event loop.
11. As a JS developer, I want `findZervBin()`, so that I can run the binary myself for anything the API does not cover.
12. As a JS developer, I want a `ZervError` with a `kind` such as `NoTagsFound`, so that I can handle specific failures without parsing messages.
13. As a JS developer, I want the package to support Node 22 and later as ESM, with `require()` working on Node 22.12+, so that both module styles can use it.
14. As a Python user, I want `source="none"` to type-check, so that I no longer need a `ty: ignore`.
15. As a Python user, I want a `config_file` option, so that I can use every CLI option from Python.
16. As a Python user, I want every keyword I use today (`repo_path`, `stdin`, …) to keep working, so that upgrading zerv does not break my code.
17. As a Python user, I want `zerv.ZervError` with a `.kind`, so that I can handle `NoTagsFound` or `VcsNotFound` reliably.
18. As a Python user who catches `RuntimeError` today, I want `ZervError` to subclass `RuntimeError`, so that my existing handlers keep working.
19. As a bakefile maintainer, I want to replace the message matching in my versioning space with `e.kind`, so that rewording a zerv message cannot break my fallback.
20. As a Rust developer, I want `zerv::flow(FlowOptions { .. })`, so that I can compute a version in-process without running a subprocess.
21. As a Rust developer, I want option structs that implement `Default`, so that I set only the fields I need with `..Default::default()`.
22. As a Rust developer, I want the API to return `Result<String, ZervError>`, so that it matches the Python and JS APIs and the CLI output.
23. As a Rust developer, I want the API to give exactly the same output as the CLI with the same options, so that I can trust either.
24. As a Rust developer, I want the docs.rs page to show only the curated API, so that I am not misled into using internals.
25. As a Rust developer who already uses internal modules, I want them to keep compiling for now, so that this release does not break my build.
26. As a zerv contributor, I want the option names and allowed values for all wrappers generated from the CLI, so that adding a flag updates Python and TS without hand edits.
27. As a zerv contributor, I want CI to fail when generated files are stale, so that drift cannot be merged.
28. As a zerv contributor, I want a short override map for names that differ from the long flag (`repo_path` for `--directory`), so that compatibility is explicit and visible.
29. As a zerv contributor, I want the CLI to write errors as one JSON line when `ZERV_ERROR_FORMAT=json` is set, so that every wrapper parses errors the same way.
30. As a zerv contributor, I want normal CLI error output unchanged when the variable is not set, so that people using the CLI see no difference.
31. As a zerv contributor, I want JS tests in CI against the freshly built binary, so that the npm package cannot fall behind the CLI.
32. As a zerv contributor, I want the JS test suite to match the Python suite case for case, so that both wrappers are known to behave alike.
33. As a docs reader, I want Rust API examples on the docs site backed by tests, so that the examples are correct.
34. As a docs reader, I want npm install and JS/TS API pages once the package is published, so that the docs never point to a package that does not exist.
35. As a release maintainer, I want npm to publish the same git-tag version as PyPI and crates.io from the same CD run, so that all channels stay in step.
36. As a release maintainer, I want the 8 platform packages published before the main package, so that no install ever sees a main package without its binaries.
37. As a release maintainer, I want the npm channel to fail as a whole if any package fails, so that a partial release is never silently accepted.
38. As a release maintainer, I want npm trusted publishing (OIDC, with provenance), so that no npm token is stored in the repo.
39. As a release maintainer, I want `verify-release` to check npm too, so that one check covers every channel.
40. As a user of a new repo with no tags, I want `flow --fallback-tag-version 0.0.0`, so that I get a version before my first release without computing git facts myself.
41. As a user, I want zerv to keep failing by default when no tag is found, so that a missing or misformatted tag never turns silently into a `0.0.x` release.
42. As a CI user on a shallow clone, I want the fallback to refuse with a clear `ShallowRepository` error, so that a cut-off history does not publish a wrong version.
43. As a user, I want the same option on `version` and in the config file, so that it works like the other git input overrides.
44. As a bakefile maintainer, I want the option to give exactly the versions my fallback gives today, so that switching changes no versions.
45. As a user following the troubleshooting page, I want every suggested fix to work and be tested, so that the docs can be trusted.

## Implementation Decisions

- **The CLI is the binding contract.** Python and JS stay subprocess wrappers around the bundled binary. No PyO3 or napi-rs. See ADR 0001.
- **Rust library API.** Root functions `version`, `flow`, `check`, `render`. Options are plain structs with public fields and `Default`. Docs always show `..Default::default()`, since adding a field breaks callers who leave it out. They return `Result<String, ZervError>`. A structured return type may come later as an addition. The CLI subcommands call these functions, so CLI and library share one code path. The functions live at the root even though a `version` module exists, because functions and modules are separate namespaces in Rust.
- **Internal modules.** All currently public modules get `#[doc(hidden)]` in this effort and become `pub(crate)` at a later breaking release. No breaking change now.
- **Argument description.** A hidden CLI subcommand prints a JSON description of each subcommand's arguments, read from the clap definition: name, long and short flag, value type, whether it is repeatable, allowed values (from the existing constants), and help text.
- **Codegen.** A `bake` task reads that JSON and writes the generated Python module (option types and the flag table) and the generated TS (`.d.ts` types and the flag table). The Rust option struct field names follow the same naming. An override map in the codegen keeps current Python names where they differ from the long flag (for example `repo_path` for `--directory`). Names for new flags are derived automatically (snake_case for Python and Rust, camelCase for JS). Generated files are committed.
- **Python compatibility.** The public functions, keyword names, `find_zerv_bin` and `__version__` stay. Generation adds `source="none"` and `config_file`, and any other drift it finds. No keyword is removed or renamed.
- **Error contract.** When the environment variable `ZERV_ERROR_FORMAT=json` is set (added to `EnvVars`), the CLI writes one JSON line to stderr on failure, `{"kind": "<ZervError variant>", "message": "<Display text>"}`, and exits non-zero. The `kind` strings are a public, stable contract: renaming a variant is a breaking change. Without the variable, output is unchanged. Wrappers always set the variable.
- **Python errors.** `zerv.ZervError(RuntimeError)` with `.kind` and `.message`. Exported from the package.
- **JS package.** It lives in its own directory in the repo, named `zerv-version` on npm. ESM only, `engines: node >=22`, written in TypeScript and compiled with `tsc`, with types shipped. Exports: `version`, `flow`, `check`, `render` (Promise-returning), `versionSync`, `flowSync`, `checkSync`, `renderSync`, `findZervBin`, `ZervError`, and the generated types. Options are one camelCase object. Positional arguments match Python (`check(version, opts)`, `render(version, opts)`).
- **Finding the binary in JS.** `ZERV_BIN` if set, otherwise the binary from the platform package that matches `process.platform` and `process.arch` (with musl detection on Linux). Otherwise a clear `ZervError` naming the platform and the expected package.
- **npm layout (built and tested now, published later).** One package per target in `build-bin.yml` (8: linux x64/arm64 gnu and musl, darwin x64/arm64, win32 x64/arm64), each holding only the binary, with `os`, `cpu` and `libc` fields, named `@wisl/zerv-<platform>-<arch>[-<libc>]` under the publishing account's personal scope. The main package lists them as `optionalDependencies` at the exact same version. CI generates the platform packages from the build artifacts.
- **Publishing (out of scope, see `.tracker/backlog/npm-publish.md`).** Waits on bakefile's stepped publish: build in parallel, upload once. Upload order: all platform packages, then `zerv-version`. One git-tag version for every channel. If any npm package fails, the npm channel fails. A version already on npm counts as success. OIDC trusted publishing with provenance. `verify-release` gets an npm check.
- **Fallback tag version.** `--fallback-tag-version <VERSION>` sits in the common overrides next to `--tag-version`, so it is on `flow` and `version`, and it can be set at the top level of the config file. The default stays an error. Distance with no tag is the number of commits reachable from `HEAD`. Precedence: explicit `--tag-version`, then the real tag, then the fallback. Passing both flags is a conflict. The fallback is not applied for non-git sources (it is an error if passed on the command line). A shallow repo with no tag and the fallback set gives a new `ShallowRepository` kind. Shallowness is detected with `git rev-parse --is-shallow-repository`. Details in ticket 09.

## Testing Decisions

- A good test drives a public entry point with real inputs and checks observable output (a string, an error kind, an exit code). No mocks of the binary, and no assertions on internal helpers.
- **Seam A, the CLI binary (existing).** The argument-description subcommand, `ZERV_ERROR_FORMAT=json` output for representative `kind`s (`NoTagsFound`, `VcsNotFound`, an invalid-argument error), output unchanged without the variable, and the existing suite still passing after the CLI moves onto the library API. Prior art: integration tests via `TestCommand::run_with_stdin()`, Docker-gated git fixtures (`ZERV_TEST_NATIVE_GIT=false ZERV_TEST_DOCKER=true`).
- **Seam A also covers the fallback tag version (ticket 09):** untagged, tagged, shallow (including a worktree), empty repo, conflicts, the config-file value, and an equivalence test against bakefile's current fallback output.
- **Seam B, the Rust root functions (new).** A new integration-test module with a few cases per function, each checking that the library returns the same string or error as the CLI with the same options. It does not repeat the whole CLI suite. Prior art: the same fixtures and `get_git_impl()`.
- **Seam C, the Python public functions (existing).** Extend the parametrized-kwargs suites with `source="none"`, `config_file`, `ZervError` and `.kind`, `isinstance(e, RuntimeError)`, and every existing keyword still accepted. Prior art: the Python wrapper test suite run by `bake test-python`.
- **Seam D, the JS public functions (new).** `node:test` suite that matches the Python suite case for case, covering async and sync forms, camelCase options, `ZervError.kind`, and `findZervBin()` with `ZERV_BIN`. Runs in a new Node 22 job in the test workflow against the freshly built debug binary.
- **Codegen.** No unit tests. A CI step reruns the codegen and fails on any diff. Seams C and D test what it generates.
- **Docs.** Rust API examples get tests in the docs-site examples test module, with reference comments, as the documentation standards require.

## Out of Scope

- Publishing to npm, `verify-release` for npm, and npm and JS docs: waits on bakefile's stepped publish. Tracked in `.tracker/backlog/npm-publish.md`.
- Native bindings (PyO3, napi-rs).
- A structured version object as a return type in any language.
- Making internal Rust modules `pub(crate)` (a later breaking release).
- Changes in bakefile (dropping the `ty: ignore`, switching to `.kind`). Tracked in bakefile's backlog.
- CommonJS builds, and Node earlier than 22.

## Further Notes

- The npm name `zerv` is taken by an unrelated package. `zerv-version` matches PyPI. It was claimed on 2026-12-06 with a placeholder `0.0.0` release, and the platform packages use the personal `@wisl` scope (no org for now).
- Tickets 01, 02, 03 and 09 can start at once. 04 needs 02 and 03, 05 needs 04, and 07 needs 01.
- After the first release with tickets 02 and 03, bakefile can drop its workaround (bakefile backlog `zerv-typed-errors`).
- 01 and 02 both settle option names: 01 by hand in the Rust structs, 02 through the codegen override map. Both use the current Python keyword names. Whichever lands second checks they agree.
- 01 and 03 both touch the CLI's error and exit path, so expect a small merge conflict if they run in parallel.
- State on 2026-12-06: the Python package ships the binary through maturin's `bin` bindings, and the wrapper runs it as a subprocess. Its tests run with `bake test-python` in the test workflow. A diff of Python `flow()` against `zerv flow --help` found `--config-file` missing, and the Python `Source` type lacks `"none"`. 02 should rerun that diff for every subcommand.
- 09 adds a `ZervError` variant (`ShallowRepository`), so it touches the same kind list as 03. Whichever lands second adds it to the documented list.
- bakefile's versioning space (`bakelib` base spaces) is the main known caller of the Python API: it uses `source="none"` with a type ignore and matches error messages. It is the first consumer to check against 02 and 03.

## Follow-up in bakefile (after 02, 03 and 09 are released)

Tracked in bakefile's `.tracker/backlog/zerv-typed-errors.md`. Code found on 2026-12-06:

- **Versioning space** (`bakelib` base spaces, `_versioning.py`):
    - Delete `_untagged_flow`, the `_git()` helper, the `subprocess` import and the `_NO_REACHABLE_TAG` constant. This removes the `ty: ignore` on `source="none"` along with them.
    - In `_git_flow`, call `zerv.flow(schema=..., output_format=..., fallback_tag_version="0.0.0")`.
    - Replace `except RuntimeError` plus the `"Not in a git repository"` text search with `except zerv.ZervError as e` and `e.kind == "VcsNotFound"`. Keep raising bakefile's own "has no version: not in a git repository" message. Drop `_NOT_A_GIT_REPO`.
- **Tests** (`tests/unit/bakelib/spaces/base/test_versioning.py`, `tests/unit/bakelib/spaces/misc/test_service.py`): they mock `zerv.flow` with `RuntimeError("zerv command failed: Error: ...")` side effects (`NO_TAGS`, outside-repo, "something else"). Switch them to `zerv.ZervError` with a `kind`, remove the untagged-fallback cases that called `flow` twice, and add a case where the fallback option is passed through.
- **Docs** (`docs/site/bakelib/spaces.mdx`, Version section, and the bakebook README versioning paragraph): both promise that a shallow CI clone counts from `0.0.0`. Change them to say a new repo counts from `0.0.0`, while a shallow clone with no visible tag fails and needs `fetch-depth: 0`. That is a documented behaviour change for bakefile users, so it goes in the release notes.
- **Dependency:** raise the `zerv-version` lower bound in `pyproject.toml` from `>=0.8.0` to the release that ships 02, 03 and 09.
- **Workflows:** the managed `test.yml` and `security.yml` and bakefile's own workflows already use `fetch-depth: 0`. Check every other managed or zerv-flow job that runs `bake version` or the publish step for a shallow checkout.
- **No change needed:** the Python and Rust spaces only call `zerv.render`, which keeps its signature, and a `RuntimeError` handler still catches `ZervError`.
