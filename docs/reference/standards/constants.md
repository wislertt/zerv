# Constants

Use the constant, not a bare string, for a field, format, source or schema name and for an environment variable:

- Fields, formats, sources and the other shared names: the modules of `crate::utils::constants` (`rust/src/utils/constants.rs`), such as `shared_constants::MAJOR`, `formats::SEMVER` and `sources::GIT`.
- Schema presets: `crate::schema::schema_preset_names` (`rust/src/schema/names.rs`), such as `schema_preset_names::STANDARD`.
- Environment variables: `crate::config::EnvVars` (`rust/src/config/env.rs`).
