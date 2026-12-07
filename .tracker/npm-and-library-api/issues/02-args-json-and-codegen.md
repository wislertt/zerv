# 02 Argument JSON, codegen and regenerated Python

Status: resolved
Blocked by: none
Spec: ../spec.md

## What to build

A hidden CLI subcommand that prints a JSON description of each subcommand's arguments from the clap definition (name, flags, value type, repeatable, allowed values from constants, help). A `bake` task that writes the generated Python module (option types and the flag table) from that JSON, with an override map that keeps current Python names (`repo_path` for `--directory`, …). The Python public functions use the generated module. A CI step reruns the codegen and fails on a diff. The TS output of the codegen is added in ticket 04.

## Acceptance criteria

- [x] The hidden subcommand prints valid JSON covering every argument of `version`, `flow`, `check` and `render`, and is not shown in `--help`
- [x] Python accepts `source="none"` and `config_file`, and type-checks them
- [x] Every existing Python keyword is still accepted (seam C test)
- [x] CI fails when generated files are stale
- [x] Seam A test for the hidden subcommand's output shape

## Comments

- 2026-12-06: Hidden `zerv describe-args` (src/cli/describe_args.rs) prints the JSON; `bake codegen` (scripts/codegen/) writes python/zerv/_generated.py, override map in scripts/codegen/overrides.py; `bake codegen --check` runs in the test workflow's rust job. Python gains source="none", config_file and verbose on every command, list values for repeatable flags and template strings for numeric flags; no keyword removed. Diff against `zerv <cmd> --help` for all four commands shows no missing flag. Seam A: tests/integration_tests/describe_args.rs; seam C: tests/python/test_options.py.
