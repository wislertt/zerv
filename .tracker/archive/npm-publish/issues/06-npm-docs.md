# 06: npm install docs and the JS/TS API page

Status: resolved

**What to build:**

- The install docs list npm.
- A JS/TS API page shows the async and sync calls and `ZervError.kind`.
- The Python API docs cover `ZervError` and `.kind` if they don't already.
- Every example is backed by a test, per the repo's test-driven documentation rule.

These docs reach `main` in the same squash merge as the release.

**Blocked by:** None (can start immediately)

- [x] Every new example has its reference comment and passing test under `bake test`.
- [x] The docs site renders the new pages locally.

## Comments

### 2026-12-14: implemented on `ticket/06-npm-docs` (e2479ea, 2164a0a)

What changed:

- `docs/site/library/javascript.mdx` (new, under "Library API" in `docs.json`): add the package, options, `version` async and `versionSync`, `flow`, `check`, `render`, errors with `ZervError.kind`, logging.
- `docs/site/getting-started/installation.mdx`: npm requirements (Node 22+), `npm install`, `npm install -g`, `npx zerv-version --version`, npm uninstall, a Python `zerv.ZervError` / `.kind` example (the Python docs only mentioned it in prose on `cli/zerv.mdx`), and a link to the JS/TS page.
- `cli/zerv.mdx` names the JavaScript package next to Python for `ZERV_ERROR_FORMAT`. `index.mdx`, the `docs.json` footer and SEO links, and `README.md` list npm.

Evidence:

- Tests: 6 JS examples in `nodejs/tests/docs.test.ts` (suite `javascript api page`, one test per example, reference comments `nodejs/tests/docs.test.ts:javascript api page > <name> example`), and the Python example in `python/tests/test_errors.py:test_errors_documentation_example`. Expected values are the Rust API page's tested outputs.
- `bake -c lint test`: EXIT=0, lint 22 passed, test 7 passed (rust-crate 906 + 2605, python-package 160, npm-package including `javascript api page` 6/6). The first attempt stopped at `maturin develop` (exit 127: `maturin` not on PATH outside the venv); rerun with `.venv` activated.
- Render: `bake docs-check` (`mint broken-links`): no broken links. `mint dev --port 3517` served `/library/javascript`, `/getting-started/installation` and `/cli/zerv` with HTTP 200, the new code blocks present in the HTML and no `Corresponding test` comment leaked. Checked by HTTP fetch, not a visual screenshot.
- Install commands (`npm install`, `npx`) carry no test, like the existing pip, uv and cargo lines: they need the real npm release (tickets 08 and 11).
