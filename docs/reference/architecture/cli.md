# CLI

`zerv --help` and `zerv <command> --help` list the commands, options and defaults. This page holds how they fit together.

- `zerv version` computes a version from the source and the options.
- `zerv flow` wraps `zerv version` and works out the prerelease part from the branch.
- `zerv check` validates a version string.
- `zerv render` converts or reformats a version string.

`--source` decides where the version data comes from:

- `git` reads the repository.
- `stdin` reads Zerv RON, and is the only source that reads standard input.
- `none` reads nothing: the override options give all the data.

`--schema` takes a preset name from `rust/src/schema/names.rs`, and `--schema-ron` a custom schema.
