# 05 npm platform packages and binary resolution

Status: resolved
Blocked by: 04
Spec: ../spec.md

## What to build

Platform packages are named `@wisl/zerv-<platform>-<arch>[-<libc>]` (for example `@wisl/zerv-darwin-arm64`, `@wisl/zerv-linux-x64-musl`, `@wisl/zerv-win32-arm64`), under the publishing account's personal scope. Users install only `zerv-version`, so these names can move to an npm org in a later release without affecting anyone. A script that generates the 8 platform package manifests (one per `build-bin` target, with `os`, `cpu` and `libc`), each holding only the `zerv` binary, and writes the main package's `optionalDependencies` at the exact same version. `findZervBin()` resolves `ZERV_BIN`, then the platform package matching `process.platform`, `process.arch` and libc (musl detection on Linux), and otherwise throws a `ZervError` naming the platform and the expected package. The `zerv` bin entry of the main package launches the resolved binary. Nothing is published.

## Acceptance criteria

- [x] The script produces 8 valid platform packages from a directory of built binaries
- [x] Packing the main package and the host's platform package, installing them in a temporary project, and running `npx zerv --version` works (local check, documented in the ticket comments)
- [x] Unit-level `node:test` cases for platform-to-package mapping, including musl, and for the missing-package error
- [x] Ships no postinstall script

## Comments

- 2026-12-06 (ticket/05-npm-platform-packages): built test-first.
    - `npm/zerv-version/src/platforms.ts`: the 8 targets (package name, `os`, `cpu`, `libc`, Rust target, binary name), `platformTarget()` and `hostLibc()` (musl when `process.report` has no `glibcVersionRuntime`). Linux packages carry `libc: ["glibc"]` or `["musl"]`.
    - `findZervBin()` resolvers: `ZERV_BIN`, then the host's platform package (`createRequire(...).resolve("<pkg>/package.json")`, binary at the package root). The not-found `BinaryNotFound` error names the platform and the expected package. `ZERV_BIN` pointing at a non-file still throws without falling through.
    - `bin.zerv` -> `dist/cli.js`: runs the resolved binary with `stdio: "inherit"`, forwards args, exit code and signal; prints the `ZervError` and exits 1 when no binary is found.
    - `npm/zerv-version/scripts/platform-packages.ts` (`npm run platform-packages -- --binaries <dir> --out <dir> --version <v> [--main-package <dir>]`): reads the `build-bin` asset names (`zerv-<rust target>[.exe]`), writes one package per target (`package.json` + binary, mode 755, `files: [binary]`, `preferUnplugged`), and with `--main-package` sets that package's `version` and `optionalDependencies` to the same version. The committed `package.json` keeps no `optionalDependencies`, so `npm ci` does not look up unpublished packages.
    - Tests: `test/platforms.test.ts` (mapping incl. musl, unsupported hosts), `test/find-zerv-bin.test.ts` (error names the package; resolution from a platform package on `NODE_PATH`), `test/cli.test.ts` (JS counterpart of `tests/python/test_main.py`, plus exit code, stderr and stdin forwarding, and no install scripts), `test/platform-packages.test.ts` (8 manifests, `npm pack --dry-run` contents and mode, main package pins, missing binary fails).
    - CI wiring to build the platform packages from `build-bin` artifacts is left for `.tracker/backlog/npm-publish.md`: `build-bin` only uploads to the GitHub release today, so it needs new artifact uploads and a job that belongs with the publish flow.
- Local pack-and-install check (macOS arm64, Node 26, npm 11), in `/tmp/zerv-npm-check.*` outside the repo:

    ```sh
    W=$(mktemp -d /tmp/zerv-npm-check.XXXX); mkdir -p $W/bins $W/main
    # placeholder files for the 7 other assets, the real debug binary for the host
    cp target/debug/zerv $W/bins/zerv-aarch64-apple-darwin
    cp -R npm/zerv-version/package.json npm/zerv-version/dist $W/main/
    node npm/zerv-version/scripts/platform-packages.ts --binaries $W/bins --out $W/packages \
        --version 0.0.0-local.1 --main-package $W/main
    cd $W && npm pack ./main ./packages/zerv-darwin-arm64 --pack-destination $W
    mkdir project && cd project && npm init -y
    npm install $W/zerv-version-0.0.0-local.1.tgz $W/wisl-zerv-darwin-arm64-0.0.0-local.1.tgz
    npx zerv --version
    ```

    Result: install added 2 packages with no error (the 7 other optional platform packages were skipped). `npx zerv --version` printed `zerv 0.0.0` with exit 0, an invalid flag exited 2, `npx zerv render 1.2.3-rc.1 --output-format pep440` printed `1.2.3rc1`, the installed binary kept mode 755, `findZervBin()` resolved `node_modules/@wisl/zerv-darwin-arm64/zerv`, and the installed `zerv-version` has no install scripts.
