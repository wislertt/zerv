# Module Architecture

Read `docs/adr/0002-one-folder-per-language.md` before adding a top-level folder, a bake command or a file the published crate needs.

## Key Modules

- **`rust/src/vcs/`**: Version Control System abstraction (Git only) - extracts metadata
- **`rust/src/version/`**: Version format implementations (PEP440, SemVer, Zerv)
- **`rust/src/pipeline/`**: Data transformation layer
- **`rust/src/schema/`**: Schema and preset management (RON-based)
- **`rust/src/cli/`**: Command-line interface
- **`rust/src/test_utils/`**: Shared testing utilities and infrastructure
