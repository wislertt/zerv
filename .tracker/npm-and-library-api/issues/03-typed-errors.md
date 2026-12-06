# 03 Typed errors (CLI JSON error mode, Python ZervError)

Status: ready-for-agent
Blocked by: none
Spec: ../spec.md

## What to build

When `ZERV_ERROR_FORMAT=json` is set (added to `EnvVars`), the CLI writes one JSON line to stderr on failure, `{"kind": "<ZervError variant>", "message": "<Display>"}`, and exits non-zero. Without it, output is unchanged. Python sets the variable and raises `zerv.ZervError(RuntimeError)` with `.kind` and `.message`, exported from the package. The `kind` strings are a stable public contract.

## Acceptance criteria

- [ ] Seam A: JSON error output for `NoTagsFound`, `VcsNotFound` and an invalid-argument error, and unchanged plain output without the variable
- [ ] Seam C: Python raises `ZervError` with the right `.kind`, and `isinstance(e, RuntimeError)` holds
- [ ] The `kind` contract is documented in the reference docs

## Comments
