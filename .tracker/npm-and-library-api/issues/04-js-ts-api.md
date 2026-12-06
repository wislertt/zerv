# 04 JS/TS API package

Status: ready-for-agent
Blocked by: 02, 03
Spec: ../spec.md

## What to build

The `zerv-version` npm package in its own directory: ESM only, Node >=22, TypeScript compiled with `tsc`. Extend the codegen from 02 to write the TS types and flag table (camelCase names). Exports `version/flow/check/render` (Promise), their `*Sync` forms, `findZervBin`, `ZervError` (with `.kind`, built from the JSON error line from 03) and the generated types. In this ticket `findZervBin` resolves only `ZERV_BIN`. Platform packages come in 05.

## Acceptance criteria

- [ ] Seam D: `node:test` suite matching the Python suite case for case, covering async and sync, camelCase options, `ZervError.kind` and `findZervBin` with `ZERV_BIN`
- [ ] A Node 22 job in the test workflow builds the debug binary and runs the suite with `ZERV_BIN`
- [ ] The codegen staleness check covers the TS output
- [ ] Positional arguments match Python (`check(version, opts)`, `render(version, opts)`)

## Comments
