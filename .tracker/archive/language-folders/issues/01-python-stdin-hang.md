# 01: Python API never hangs on an inherited stdin

**What to build:** A Python caller whose process has an open, non-terminal stdin (CI, agent shells) gets an answer from `zerv.version()`, `flow`, `check` and `render` instead of a hang. Today the wrapper runs the bundled binary without giving it a stdin, so the binary inherits the caller's and waits for it to end. The wrapper gives the binary an empty stdin unless the caller passes `stdin=`, as the JS wrapper already does. `python -m zerv` keeps passing its stdin through, so CLI pipelines still work. Check that the Rust library API never reads the process's stdin; fix it the same way if it does. Spec: `../spec.md` (user stories 27 to 30).

**Blocked by:** None (can start immediately)

**Status:** resolved

- [x] A test calls the Python API in a process whose stdin is a pipe that never closes, and the call returns within a short timeout
- [x] Passing `stdin=` still reaches the binary (existing stdin tests pass)
- [x] `python -m zerv` still reads piped stdin
- [x] The Rust library API is checked, with a test if it needed a fix
- [x] `bake -c lint test` passes

## Comments

- 2026-12-07: `python/zerv/_runner.py` now runs the binary with `input=stdin or ""`, so it gets an empty, closed stdin unless the caller passes `stdin=`. New test `test_api_returns_when_inherited_stdin_never_closes` (in `tests/python/test_stdin.py`) runs `version`, `flow`, `check` and `render` in a child whose stdin is a pipe left open; all four hung before the fix. `test_python_m_zerv_reads_piped_stdin` (in `tests/python/test_main.py`) guards that `python -m zerv` still passes piped stdin through (unchanged `execvp`/`subprocess.run` inheritance). Rust library API: no fix needed. Only `cli/app.rs::extract_stdin_once` reads the process stdin, and only the binary's `run_with_args` calls it; `api::execute` takes stdin solely from `VersionOptions.stdin`/`FlowOptions.stdin` and passes `None` for check and render. Note the binary reads stdin for every subcommand, check and render included, which is why all four API calls hung.
