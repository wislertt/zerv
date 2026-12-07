# 01: Python API never hangs on an inherited stdin

**What to build:** A Python caller whose process has an open, non-terminal stdin (CI, agent shells) gets an answer from `zerv.version()`, `flow`, `check` and `render` instead of a hang. Today the wrapper runs the bundled binary without giving it a stdin, so the binary inherits the caller's and waits for it to end. The wrapper gives the binary an empty stdin unless the caller passes `stdin=`, as the JS wrapper already does. `python -m zerv` keeps passing its stdin through, so CLI pipelines still work. Check that the Rust library API never reads the process's stdin; fix it the same way if it does. Spec: `../spec.md` (user stories 27 to 30).

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] A test calls the Python API in a process whose stdin is a pipe that never closes, and the call returns within a short timeout
- [ ] Passing `stdin=` still reaches the binary (existing stdin tests pass)
- [ ] `python -m zerv` still reads piped stdin
- [ ] The Rust library API is checked, with a test if it needed a fix
- [ ] `bake -c lint test` passes

## Comments
