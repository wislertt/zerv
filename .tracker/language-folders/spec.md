# One folder per language: rust/, python/, nodejs/

Status: ready-for-agent

Decision record: ADR 0002 (one folder per language, driven by one root Bakebook). Grilled with the user on 2026-12-07 and backed by two proofs of concept, whose findings are in the ADR and in bakefile's backlog note "zerv-poc-findings".

## Problem Statement

zerv ships one Rust core three ways: a crate on crates.io, a wheel on PyPI (`zerv-version`) and a package on npm (`zerv-version`). The repo shows three different shapes for them. The crate and the Python package share the repo root, with Python tests nested inside the Rust tests folder, while the npm package sits two levels down under an `npm/` folder with its own source and test folders. A contributor cannot tell which root files belong to which package.

Because the crate is the repo root, its crates.io package ships everything nobody excluded by hand: the docs, the npm package, the Python package, the issue tracker, agent settings, the uv lockfile and more.

The npm package is managed with npm. The maintainer wants bun, and no `package-lock.json`.

The single `bakefile.py` has grown to nearly 500 lines that mix the Bakebook, maturin wheel helpers, the npm smoke test, CI tweaks and test wiring, so it is hard to find or change one concern.

The Python API hangs when the calling process has an open stdin that is not a terminal, which is normal in CI and agent shells: the bundled binary inherits that stdin and waits for it to end. The JS API does not have this problem.

## Solution

Each language gets one top-level folder with the same inner shape: a manifest, a source folder and a tests folder. `rust/` holds the crate, `python/` the wheel and `nodejs/` the npm package. The root keeps only repo-wide things: a virtual Cargo workspace, a non-published Python project that is the environment for bakefile itself, docs, CI, the tracker and tooling.

Contributors keep working from the root exactly as today: one Root bakebook still runs lint, test, codegen, version and publish across all three languages. Its Spaces are pointed at their folders through `bakelib_next`, a Staging package holding the bakelib changes until a bakefile release ships them. zerv-specific commands move out of `bakefile.py` into small mixin modules that `bakefile.py` composes.

The crate publishes from an allowlist, so crates.io gets only source, manifest, lockfile, README and license. The npm package uses bun. The Python API gives the binary an empty stdin unless the caller passes one.

## User Stories

1. As a contributor, I want the top-level folders to name the three packages, so that I can tell at a glance which files belong to the crate, the wheel and the npm package.
2. As a contributor, I want every language folder to have the same manifest, source and tests shape, so that moving between languages needs no relearning.
3. As a contributor, I want the Python tests to live with the Python package, so that I do not find them nested inside the Rust tests.
4. As a contributor, I want the npm package's tests folder named like the others, so that the shape is the same everywhere.
5. As a contributor, I want to run `bake lint` from the root and have it cover all three languages, so that one command still checks everything.
6. As a contributor, I want to run `bake test` from the root and have it build the binary once and test Rust, Python and JS, so that the full check is unchanged.
7. As a contributor, I want `bake codegen` and `bake codegen --check` to keep working, so that the Python and TS option types stay generated from the CLI.
8. As a contributor, I want `cargo build`, `cargo test` and `cargo run` to work from the root, so that my Rust habits and editor setup keep working.
9. As a contributor, I want one shared `target/` and `Cargo.lock` at the root, so that the Python and JS tests find the binary where they do today.
10. As a contributor, I want one `.venv` and one `uv.lock` at the root, so that the bakefile tooling and the Python package share one environment.
11. As a contributor, I want the Python package to be editable in that environment, so that Python tests run against my working copy.
12. As a JS contributor, I want to install and run scripts with bun, so that the repo uses the package manager the maintainer chose.
13. As a JS contributor, I want `bake lint` to fail if a `package-lock.json` appears, so that npm lockfiles do not creep back.
14. As a JS contributor, I want the JS tests and the smoke test to still run on Node, so that they test what users actually run.
15. As a contributor, I want `bakefile.py` to be short and only compose Spaces and mixins, so that I can see the Bakebook's shape at a glance.
16. As a contributor, I want each zerv-specific concern (wheel build, npm distribution, CI tweaks, test wiring, codegen) in its own module, so that I can change one without reading the rest.
17. As a contributor, I want every `bake` command name, option and default to stay the same after the split, so that my muscle memory and CI keep working.
18. As a contributor, I want the bakefile tooling's own Python code to still be linted, so that moving the package's lint into `python/` does not leave root code unchecked.
19. As a contributor, I want docs that point at tests to point at the moved paths, so that the "corresponding test" references stay true.
20. As a contributor, I want the agent instructions and reference docs to name the new paths, so that agents and people follow the right layout.
21. As a crates.io user, I want the crate to contain only source, manifest, lockfile, README and license, so that downloads are small and leak nothing internal.
22. As a crates.io user, I want the crate's README and license to be present, so that the crates.io page and license checks work.
23. As a `cargo install --locked` user, I want the published lockfile to be in the crate, so that I get the tested dependency versions.
24. As a maintainer, I want a check that fails if the crate's file list grows past the allowlist, so that leaks cannot return silently.
25. As a PyPI user, I want the wheel and sdist to be the same as before the move, so that installing `zerv-version` does not change.
26. As an npm user, I want the package's contents and behaviour to be the same as before the move, so that nothing changes for me.
27. As a Python caller in CI, I want `zerv.version()`, `flow`, `check` and `render` to return when my process has a piped stdin, so that my build does not hang.
28. As a Python caller, I want passing `stdin=` to still feed the binary, so that piping a version in still works.
29. As a CLI user of `python -m zerv`, I want piped stdin to still reach the binary, so that `zerv flow | zerv render` style pipelines keep working.
30. As a Rust library user, I want the library API never to read the process's stdin, so that it cannot hang the same way.
31. As a maintainer, I want `bake version` to check that the crate, the wheel and the npm package carry one version, so that a mismatch fails before release.
32. As a maintainer, I want the release version written to all three manifests, so that publishing sets one version everywhere.
33. As a maintainer, I want generated CI to cache and install from the right lockfiles in their folders, so that CI stays fast and correct.
34. As a maintainer, I want `bake -n` to change nothing on disk, so that a dry run is safe to try, including not rewriting `Cargo.toml` and not deleting the rustup cache.
35. As a maintainer, I want CI installs of the npm package to skip dependency lifecycle scripts, so that the safety flag survives the move to a subfolder.
36. As a bakefile maintainer, I want every bakelib change zerv needed to sit in `bakelib_next` at the path it will have in bakelib, so that moving it upstream is a copy.
37. As a bakefile maintainer, I want each staged change to come with tests that move across with it, so that bakelib gets them tested.
38. As a bakefile maintainer, I want any bakelib code that had to be copied rather than hooked kept in one marked module, so that I know what to delete once bakelib has the hooks.
39. As a bakefile maintainer, I want a Space with no project dir set to behave exactly as today, so that other bakelib users are unaffected.

## Implementation Decisions

- **Layout.** Top-level `rust/`, `python/` and `nodejs/` (folder-name survey in ADR 0002). Each has its manifest, a source folder and a tests folder. The npm package's former nesting under `npm/` goes away; its test folder is renamed to match the others.
- **Rust.** The root Cargo manifest becomes a virtual workspace whose only member is `rust/`; shared settings (profiles, lints) and the toolchain, rustfmt and clippy configs stay at the root, and so do `Cargo.lock` and `target/`. The crate's package section, version included, moves to the member. The crate publishes from an `include` allowlist in the style of clap: source, its own manifest, the lockfile, the README and the license. The README is referenced from the root; the license reaches the crate folder through a symlink to the root file, with the SPDX license field kept.
- **Python.** The member's manifest is the published maturin package (`bindings = "bin"`, Python sources in a `src` folder, the Rust manifest found through maturin's manifest path). The root Python project is not published: it holds the dev dependency group, tool settings and the test-PyPI index, and is the uv workspace root with `python/` as its member. It keeps depending on bakefile without the `lib` extra, because that extra depends on `zerv-version`, which is now a workspace member.
- **Node.** bun is the package manager and script runner, with a committed bun lockfile in `nodejs/` and no npm lockfile. Tests and the smoke test still run on Node. There is no root JS manifest.
- **One Root bakebook.** It inherits the Rust, Python and Bun Spaces through `bakelib_next`, each pointed at its folder, plus the repo-level Spaces it has today. Its version check covers all three manifests. Where two Spaces bring a command with the same name (BunSpace's `build` and zerv's release `build`), zerv's existing command keeps its behaviour.
- **`bakelib_next` interface** (from the second proof of concept). A single shared project dir cannot work because the three Spaces end up in one class, so each Space gets its own setting:

    ```python
    class RustSpace:
        rust_project_dir: str = "."


    class PythonSpace:
        python_project_dir: str = "."


    class BunSpace:
        node_project_dir: str = "."  # on the Node base Space
    ```

    The default `"."` is today's behaviour. Inside, every manifest read and every command a Space runs targets its folder. Lockfile, `target/` and `.venv` lookup walks up from the folder to the workspace root. The base lint step helper takes a working directory, so per-folder lint is a hook, not a copied method. RustSpace reads the member's manifest (fixing the crash on a virtual root) and understands an inherited workspace version. Node Spaces get a `package.json` version source.

- **`bakelib_next` shape.** It mirrors bakelib's module paths and is written as the upstream design. Any bakelib method body that has to be copied rather than hooked goes into one marked compatibility module, each copy noting the bakelib version it came from.
- **Staged bakelib fixes** (each a section of bakefile's "zerv-poc-findings" note): RustSpace's version setter honours dry run; RustSpace's rustup temp cleanup honours dry run; BunSpace keeps `--ignore-scripts` in CI when the install command changes.
- **Stays in zerv, not bakelib:** the maturin `bindings = "bin"` wheel build, binary extraction, glibc check and maturin PyPI publisher; the npm platform packages and smoke test. Both are too niche for bakelib.
- **`bakefile.py` split.** zerv-specific commands become mixin classes, each a class with its own commands like a Space, grouped by concern: wheel build and publish, npm distribution, CI tweaks, test wiring, codegen and docs helpers. They live in a subpackage of the existing `scripts` package. Nothing local may be named `bake` or `bakefile` (bakefile ADR 0001).
- **Root Python lint.** A root lint step covers `bakefile.py`, `bakelib_next`, `scripts` and the root tests, because PythonSpace now lints `python/` only.
- **Root tooling tests** live in a root `tests` folder, laid out like bakefile's bakelib unit tests so they move across with `bakelib_next`.
- **stdin.** The Python API gives the binary an empty stdin unless the caller passes one. The Python CLI entry point keeps passing its stdin through. The Rust library API is checked for the same issue.
- **Path references move with their files:** test-reference comments in the docs and README, agent instructions, reference docs, workflows, codegen output locations, coverage and Sonar settings, pre-commit config and the npm-publish backlog note.

## Testing Decisions

- **A good test checks behaviour through a public seam, not internals.** For the moves that seam is the root `bake` commands: if `bake lint`, `bake test`, `bake version`, `bake codegen --check` and `bake smoke-js` pass unchanged after a move, the move worked. No test asserts on folder internals beyond that.
- **`bakelib_next`** is tested through a Bakebook built over small fixture projects in temp folders: a virtual Cargo workspace with a member, a uv workspace with a member, a bun package in a subfolder. Tests drive its commands and generated output: lint and test run in the right folders, generated CI has the right cache paths, hash keys, install commands and Python matrix, versions are read, set and compared across the three, dry runs leave files alone, and a Space with no project dir behaves as before. Prior art: bakefile's unit tests for the Rust, Python and Node Spaces, and bakelib's managed-content test harness, which builds temp projects.
- **Each staged bakelib fix** has a test that fails on plain bakelib 0.0.96 and passes with `bakelib_next`. Tests that touch the rustup cache use a fake home folder.
- **The crate allowlist** is checked through `cargo package --list`, failing if any file outside the allowlist appears.
- **The stdin fix** is tested through the public Python API, running a call in a process whose stdin is a pipe that never closes and requiring it to return within a timeout. Prior art: the existing Python stdin tests.
- **The `bakefile.py` split** is checked by diffing `bake --help` output and generated workflows before and after: no difference allowed.
- Test cadence follows the repo's rules: related tests while iterating, one full `bake -c lint test` per ticket.

## Out of Scope

- Publishing to npm, including an npm publisher in `bakelib_next`: no real npm publish in this spec. It stays with the npm-publish backlog note, which waits on bakefile's stepped publish.
- Moving `bakelib_next` upstream into bakefile.
- The MetaBakebook bugs from the first proof of concept (`foreach` clearing `VIRTUAL_ENV`, `uv sync` in a workspace member, oxfmt in an empty folder, `bake --help` exiting 0). They do not affect a single Root bakebook and stay in bakefile's backlog.
- Running the JS tests on the bun runtime.
- Any behaviour change to the CLI, the Rust library API or the Python and JS APIs, apart from the stdin fix.

## Further Notes

- The proofs of concept may still be under `/tmp` (`bake-meta-poc`, `bake-projdir-poc`). The second one's `bakelib_next` shows every override the design needed.
- Side effects the second proof of concept hit: same-named commands from two Spaces collide; PythonSpace's integration and all-tests commands assume root test folders; the command echo does not show the working folder; `uv run` inside `python/` rebuilds the maturin package the first time.
- `bakefile.py` is loaded as a module named `bakefile` with its folder on the import path, so root packages import without being installed.
- bakefile's backlog note "zerv-poc-findings" carries the context for each staged fix.
