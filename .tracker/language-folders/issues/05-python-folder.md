# 05: Python lives in python/

**What to build:** The Python package lives in `python/` with its sources in a `src` folder and its tests beside them. `python/`'s manifest is the published maturin package (`bindings = "bin"`, finding the crate in `rust/`). The root Python project is not published: it is bakefile's own environment (dev group, tool settings, test-PyPI index) and the uv workspace root with `python/` as member, still depending on bakefile without the `lib` extra. One root `.venv` holds the tools and the editable package. PythonSpace points at `python/` through `bakelib_next`'s `python_project_dir`, with its test commands finding tests there. A root lint step keeps `bakefile.py`, `bakelib_next`, `scripts` and the root tests linted. The wheel and sdist are the same as before. Spec: `../spec.md` (user stories 2, 3, 10, 11, 18, 25, 31).

**Blocked by:** 01 (Python API never hangs on an inherited stdin), 03 (Rust lives in rust/)

**Status:** ready-for-agent

- [ ] `uv sync` at the root gives one `.venv` with the dev tools and `zerv-version` editable
- [ ] The wheel holds the same Python files, type marker and binary as before, and the sdist builds
- [ ] A deliberate lint error in root tooling code fails `bake lint`
- [ ] A fixture Bakebook over a uv workspace with a member lints, tests and reads and sets the version
- [ ] `bake version` agrees across the crate and the wheel
- [ ] No stale references to the old Python paths outside the tracker archive
- [ ] `bake -c lint test` and `bake codegen --check` pass

## Comments
