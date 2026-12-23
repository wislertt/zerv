# Let `bake test` find maturin without an activated `.venv`

Status: needs-triage

The `maturin-develop` step in `scripts/mixins/testing.py` runs `self._python_run("maturin develop")`. bakelib's `_python_run` only sets the working folder, so the command needs `.venv/bin` on `PATH`. Without it, `bake test` stops with exit 127, though `.venv/bin/maturin` exists.

- Proposal: run it through uv, as `_root_tests` in the same file runs pytest. Not tried: check that `uv run` in `python/` does not rebuild the package first.
- If that does not work, propose a line for `CONTRIBUTING.md` that `bake test` needs `.venv` activated. Only the maintainer edits that file.
