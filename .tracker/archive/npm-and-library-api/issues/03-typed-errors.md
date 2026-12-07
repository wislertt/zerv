# 03 Typed errors (CLI JSON error mode, Python ZervError)

Status: resolved
Blocked by: none
Spec: ../spec.md

## What to build

When `ZERV_ERROR_FORMAT=json` is set (added to `EnvVars`), the CLI writes one JSON line to stderr on failure, `{"kind": "<ZervError variant>", "message": "<Display>"}`, and exits non-zero. Without it, output is unchanged. Python sets the variable and raises `zerv.ZervError(RuntimeError)` with `.kind` and `.message`, exported from the package. The `kind` strings are a stable public contract.

## Acceptance criteria

- [x] Seam A: JSON error output for `NoTagsFound`, `VcsNotFound` and an invalid-argument error, and unchanged plain output without the variable
- [x] Seam C: Python raises `ZervError` with the right `.kind`, and `isinstance(e, RuntimeError)` holds
- [x] The `kind` contract is documented in the reference docs

## Comments

Resolved on `ticket/03-typed-errors`. `ZervError::kind()` comes from a strum `EnumDiscriminants` derive (`ZervErrorKind`), so new variants get a kind with no extra code. The CLI emits the JSON line in `src/cli/app.rs` `run()`. Clap usage errors map to `InvalidArgument` (exit 2), other non-`ZervError` errors to `Io`. The kind table lives in `docs/site/cli/zerv.mdx` (`## Error kinds`), and `test_every_kind_is_documented` fails when it drifts from the enum. Python: `zerv.ZervError` in `python/zerv/_errors.py` parses the last stderr line, with `kind="Unknown"` if no JSON line is found.
