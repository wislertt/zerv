# `bake test` outside `.venv` stops at maturin

- **Automated checks**: `bake test` fails at `maturin-develop` with `maturin: command not found` (exit 127) unless `.venv/bin` is on `PATH`, as `.github/workflows/test.yml` puts it. Proposed fix: `.tracker/backlog/find-maturin-without-the-venv.md`.

Seen: 2026-12-19
Seen: 2026-12-22
