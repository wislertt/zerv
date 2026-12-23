# Test the guards of verify-zerv's `prepare` and `cleanup`

Status: needs-triage

`prepare` and `cleanup` in `.agents/skills/verify-zerv/scripts/` delete from the run folder they are given, and no test runs them.

- A test in `tests/unit/` on a scratch clone, with stubs for `uv` and `bun`.
- Refused before anything is created: a run folder inside the checkout, also when its path is spelled in another case or through `/System/Volumes/Data`.
- Never run as a command: a run folder named with `$(...)` or backticks, when `env.sh` is sourced.
