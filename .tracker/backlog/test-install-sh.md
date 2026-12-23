# Test `scripts/install.sh`

Status: needs-triage

`scripts/install.sh` replaces the user's binary, and no automated test runs it.

- A test in `tests/unit/` with a stub `curl`, so it needs no network and meets no GitHub rate limit.
- The cases are the recipes in `.agents/skills/verify-zerv/features/install-sh.md`: a failed download, the rate limit, and a symlink, a directory or a link to one at `~/.local/bin/zerv`.
- One more case, in no recipe: the script run with plain `sh` instead of `bash`. It was checked once by hand on macOS and Alpine.
- BusyBox `mv` (Alpine) refuses a link loop, so the install stops with its error there. macOS does not show this.
