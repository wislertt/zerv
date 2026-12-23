# Module Architecture

## Layout

- Each published package has its own folder: `rust/` (crate), `python/` (wheel) and `nodejs/` (npm). The root holds only repo-wide things: the Cargo and uv workspaces with their lockfiles, one `bakefile.py`, docs, CI and tooling.
- The lint steps of a package see only its folder, so `scripts/mixins/root_lint.py` lints the root's own Python files (`bakefile.py`, `scripts/`, `tests/`).
- All bake commands share the root Bakebook, where two of the same name collide. Name a command for its language where that matters, such as `smoke-js`.
- crates.io gets only the files in the `include` allowlist of `rust/Cargo.toml`. A new file outside `rust/src/` that the crate needs goes in that list.

## Key Modules

- **`rust/src/vcs/`**: Version Control System abstraction (Git only) - extracts metadata
- **`rust/src/version/`**: Version format implementations (PEP440, SemVer, Zerv)
- **`rust/src/pipeline/`**: Data transformation layer
- **`rust/src/schema/`**: Schema and preset management (RON-based)
- **`rust/src/cli/`**: Command-line interface
- **`rust/src/test_utils/`**: Shared testing utilities and infrastructure
