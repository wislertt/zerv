# One way to handle publish secrets for every registry

Status: needs-triage

The npm publish spec left this out of scope. No rule says how a maintainer gives `bake deploy` a token on a local machine.

- CD stores no registry token: PyPI, TestPyPI, npm and crates.io use trusted publishing. This part is settled.
- Locally, bakelib takes `--token` or `BAKE_PUBLISH_TOKEN` and stops without one. It no longer caches the token in the system keyring.
- To decide: where the local token comes from. The option in the deleted note is fnox, with a root `fnox.toml` that holds references only, Bitwarden Secrets Manager as the source, and `FnoxSpace` in `bakefile.py`.
- To check: `bake -n deploy` reads no secret and writes nothing outside the repo.
