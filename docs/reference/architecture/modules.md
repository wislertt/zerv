# Module Architecture

## Key Modules

- **`rust/src/vcs/`**: Version Control System abstraction (Git only) - extracts metadata
- **`rust/src/version/`**: Version format implementations (PEP440, SemVer, Zerv)
- **`rust/src/pipeline/`**: Data transformation layer
- **`rust/src/schema/`**: Schema and preset management (RON-based)
- **`rust/src/cli/`**: Command-line interface
- **`rust/src/test_utils/`**: Shared testing utilities and infrastructure
