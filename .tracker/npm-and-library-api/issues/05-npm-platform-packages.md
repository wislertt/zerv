# 05 npm platform packages and binary resolution

Status: ready-for-agent
Blocked by: 04
Spec: ../spec.md

## What to build

Platform packages are named `@wisl/zerv-<platform>-<arch>[-<libc>]` (for example `@wisl/zerv-darwin-arm64`, `@wisl/zerv-linux-x64-musl`, `@wisl/zerv-win32-arm64`), under the publishing account's personal scope. Users install only `zerv-version`, so these names can move to an npm org in a later release without affecting anyone. A script that generates the 8 platform package manifests (one per `build-bin` target, with `os`, `cpu` and `libc`), each holding only the `zerv` binary, and writes the main package's `optionalDependencies` at the exact same version. `findZervBin()` resolves `ZERV_BIN`, then the platform package matching `process.platform`, `process.arch` and libc (musl detection on Linux), and otherwise throws a `ZervError` naming the platform and the expected package. The `zerv` bin entry of the main package launches the resolved binary. Nothing is published.

## Acceptance criteria

- [ ] The script produces 8 valid platform packages from a directory of built binaries
- [ ] Packing the main package and the host's platform package, installing them in a temporary project, and running `npx zerv --version` works (local check, documented in the ticket comments)
- [ ] Unit-level `node:test` cases for platform-to-package mapping, including musl, and for the missing-package error
- [ ] Ships no postinstall script

## Comments
