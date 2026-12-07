# 04 JS/TS API package

Status: resolved
Blocked by: 02, 03
Spec: ../spec.md

## What to build

The `zerv-version` npm package in its own directory: ESM only, Node >=22, TypeScript compiled with `tsc`. Extend the codegen from 02 to write the TS types and flag table (camelCase names). Exports `version/flow/check/render` (Promise), their `*Sync` forms, `findZervBin`, `ZervError` (with `.kind`, built from the JSON error line from 03) and the generated types. In this ticket `findZervBin` resolves only `ZERV_BIN`. Platform packages come in 05.

## Acceptance criteria

- [x] Seam D: `node:test` suite matching the Python suite case for case, covering async and sync, camelCase options, `ZervError.kind` and `findZervBin` with `ZERV_BIN`
- [x] A Node 22 job in the test workflow builds the debug binary and runs the suite with `ZERV_BIN`
- [x] The codegen staleness check covers the TS output
- [x] Positional arguments match Python (`check(version, opts)`, `render(version, opts)`)

## Comments

Resolved on `ticket/04-js-ts-api`. The package lives in `npm/zerv-version/` (`src/` hand-written runner, errors and `findZervBin`; `src/generated.ts` from `scripts/codegen/ts_emitter.py`, formatted with oxfmt and covered by `bake codegen --check`). Option interfaces use `?: T | undefined` so callers under `exactOptionalPropertyTypes` can pass `undefined`, and unknown option keys (including snake_case ones) throw a `TypeError`, like Python. `findZervBin` reads only `ZERV_BIN` and throws `ZervError` with the wrapper-only kind `BinaryNotFound`. The `node:test` suite in `npm/zerv-version/test/` mirrors `tests/python/` case for case in both forms, except `test_main.py`, which waits for the `zerv` bin entry in 05. Run it with `bake test-js --build` (also part of `bake test`). CI: the `js` job in `test.yml` runs it on Node 22 on Linux, macOS and Windows.
