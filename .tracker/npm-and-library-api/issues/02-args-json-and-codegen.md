# 02 Argument JSON, codegen and regenerated Python

Status: ready-for-agent
Blocked by: none
Spec: ../spec.md

## What to build

A hidden CLI subcommand that prints a JSON description of each subcommand's arguments from the clap definition (name, flags, value type, repeatable, allowed values from constants, help). A `bake` task that writes the generated Python module (option types and the flag table) from that JSON, with an override map that keeps current Python names (`repo_path` for `--directory`, …). The Python public functions use the generated module. A CI step reruns the codegen and fails on a diff. The TS output of the codegen is added in ticket 04.

## Acceptance criteria

- [ ] The hidden subcommand prints valid JSON covering every argument of `version`, `flow`, `check` and `render`, and is not shown in `--help`
- [ ] Python accepts `source="none"` and `config_file`, and type-checks them
- [ ] Every existing Python keyword is still accepted (seam C test)
- [ ] CI fails when generated files are stale
- [ ] Seam A test for the hidden subcommand's output shape

## Comments
