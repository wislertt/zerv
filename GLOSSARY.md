# zerv

zerv generates a version for any commit and ships as a CLI and as libraries on several registries. This glossary holds the terms that need a precise meaning.

## Distribution

**Main package**:
The npm package users install, `zerv-version`. It holds the JS/TS API and pins one Platform package per target as an optional dependency.
_Avoid_: root package, wrapper package

**Platform package**:
One of the 8 `@wisl/zerv-*` npm packages, each carrying the zerv binary for one OS, CPU and libc.
_Avoid_: binary package, native package

**Publish phase**:
A group of packages that must all be on the registry before the next group starts. On npm, all Platform packages form the first phase and the Main package forms the second.
_Avoid_: batch, stage

**Test registry**:
A registry that accepts a rehearsal upload and never serves users: TestPyPI for Python, a throwaway Verdaccio for npm.
_Avoid_: staging registry, mock registry

**Rehearsal**:
A full release to a Test registry, then an install from it, to catch packaging breaks in CI. It does not gate the real upload.
_Avoid_: dry run (that means no upload at all), smoke test

**Placeholder**:
A `0.0.0` release that exists only to claim a package name or to allow trusted-publisher setup. It is deprecated after the first real release.
_Avoid_: stub, dummy release
