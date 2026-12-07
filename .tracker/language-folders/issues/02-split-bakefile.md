# 02: bakefile.py composes zerv mixins

**What to build:** Prefactor with no behaviour change. zerv-specific commands and helpers move out of `bakefile.py` into mixin classes grouped by concern (wheel build and publish, npm distribution, CI tweaks, test wiring, codegen and docs helpers), each a class with its own commands like a Space, in a subpackage of the existing `scripts` package. `bakefile.py` only composes Spaces and mixins. Nothing local may be named `bake` or `bakefile` (bakefile ADR 0001). Every command name, option and default stays the same. Spec: `../spec.md` (user stories 15 to 17).

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] `bake --help` output, including each command's options, is identical before and after
- [ ] Generated workflows are unchanged after `bake lint`
- [ ] `bakefile.py` only composes Spaces and mixins
- [ ] `bake -c lint test` and `bake codegen --check` pass

## Comments
