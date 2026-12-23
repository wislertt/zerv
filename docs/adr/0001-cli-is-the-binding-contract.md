# The CLI is the binding contract for Python and JS

The Python (`zerv-version` on PyPI) and JS (`zerv-version` on npm) packages are subprocess wrappers around the bundled `zerv` binary, not native bindings (PyO3, napi-rs). One binary per target already ships through every channel, so wrappers add no new build toolchain, the CLI and wrappers cannot behave differently, and the CLI's argument definition is the single source the wrapper types are generated from. Errors cross the boundary as one JSON line on stderr when `ZERV_ERROR_FORMAT=json` is set, carrying the `ZervError` variant name as a stable `kind`.

## Considered Options

- **Native bindings (PyO3, napi-rs):** no process start-up, and structured results are possible. Rejected: two more build toolchains and release matrices, and the CLI binary would still be needed for the npm and pip CLI. The cost of a subprocess does not matter for a tool run a few times per build.
- **Hand-written wrapper types:** rejected after the Python wrapper fell behind the CLI (`source="none"`, `--config-file` missing).

## Consequences

- Rust users get an in-process API (`zerv::version` and the others). Python and JS do not, by design.
- `kind` strings and the names of generated options are public contracts: renaming a `ZervError` variant or a flag breaks the wrappers, so the release notes name it.
