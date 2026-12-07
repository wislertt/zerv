# 02: bakefile.py composes zerv mixins

**What to build:** Prefactor with no behaviour change. zerv-specific commands and helpers move out of `bakefile.py` into mixin classes grouped by concern (wheel build and publish, npm distribution, CI tweaks, test wiring, codegen and docs helpers), each a class with its own commands like a Space, in a subpackage of the existing `scripts` package. `bakefile.py` only composes Spaces and mixins. Nothing local may be named `bake` or `bakefile` (bakefile ADR 0001). Every command name, option and default stays the same. Spec: `../spec.md` (user stories 15 to 17).

**Blocked by:** None (can start immediately)

**Status:** resolved

- [x] `bake --help` output, including each command's options, is identical before and after
- [x] Generated workflows are unchanged after `bake lint`
- [x] `bakefile.py` only composes Spaces and mixins
- [x] `bake -c lint test` and `bake codegen --check` pass

## Comments

- Mixins live in `scripts/mixins/` (`bake` is ruled out by bakefile ADR 0001), one module per concern: `wheel.py` (`WheelMixin`: maturin wheel build, glibc check, PyPI and crates publishers, `build`, `publish`, version check, `uvx-install-zerv-test`), `npm.py` (`NpmMixin`: `test-js`, `smoke-js`), `ci.py` (`ZervFlowMixin`: self-repo `uses:` rewrite for zerv-flow), `testing.py` (`ZervTestMixin`: `test`, `test-rust`, `test-python`, `open-coverage`) and `codegen.py` (`CodegenMixin`: `codegen`, `extract-mermaid-svgs`). Each mixin subclasses the Space it extends (or `Bakebook`) so `ty` checks its `super()` calls; the Spaces' MRO order is unchanged. `uvx-install-zerv-test` is registered in `WheelMixin.__init__` after the method commands so it keeps its place at the end of `bake --help`. `scripts/mixins` joins `bakefile.py` in deptry's `extend_exclude`, since it imports the dev-only bake and bakelib. ADR 0002 now names `scripts/mixins/`. Checked by diffing, before and after: `bake --help`, every command's and group subcommand's `--help`, `bake -n` output of each zerv command, and the workflows after `bake lint`. All identical.
