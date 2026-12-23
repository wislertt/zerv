# verify-zerv's `prepare` and `cleanup` have no test

- **Automated checks**: no test runs `prepare` and `cleanup` in `.agents/skills/verify-zerv/scripts/`, so nothing caught that a run folder named with `$(...)` or backticks ran as a command when `env.sh` was sourced. Proposed fix: the scripts test from the maintainer's planning notes.

Seen: 2026-12-23
