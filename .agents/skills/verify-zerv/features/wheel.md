# Wheel install

## Sub-features

- `uv tool install`, `uvx` and `pip install` each give a working `zerv`.
- `python -m zerv` and the Python functions work from the wheel, also while standard input is a pipe that stays open.

## How to get to it (user POV)

`uv tool install zerv-version`, `uvx --from zerv-version zerv` or `pip install zerv-version`.

## Driving it with a shell

`prepare` did the `uv tool install`; the doctor proves it.

```bash
. "$RUN/env.sh"
uvx --from "$WHEEL" zerv --version
uv venv --quiet --seed --clear "$RUN/pip"
"$RUN/pip/bin/pip" install --quiet --no-index "$WHEEL"
"$RUN/pip/bin/zerv" --version
"$RUN/pip/bin/python" -m zerv --version
"$RUN/pip/bin/python" -c 'import zerv; print(zerv.__file__); print(zerv.render("1.2.3-rc.1", output_format="pep440"))'
```

Pass: `zerv 99.0.0` three times, a module path under `$RUN/pip/`, then `1.2.3rc1`.

With a pipe that stays open and holds nothing:

```bash
. "$RUN/env.sh"
rm -f "$RUN/open-pipe"; mkfifo "$RUN/open-pipe"; exec 3<>"$RUN/open-pipe"
unfed() { timeout 60 "$@" <&3 || { echo "exit $?: $*" >&2; kill $$; }; }
want="$(zerv version -C "$RUN/sample")"
test "$(unfed uvx --from "$WHEEL" zerv version -C "$RUN/sample")" = "$want"
test "$(unfed "$RUN/pip/bin/python" -m zerv version -C "$RUN/sample")" = "$want"
test "$(unfed "$RUN/pip/bin/python" -c 'import sys, zerv; print(zerv.version(repo_path=sys.argv[1]))' "$RUN/sample")" = "$want"
```

Pass: exit 0. `exit 124: <command>` in the output is a hang, and the block exits 143.

## Gotchas

- `--no-index` keeps `pip` off PyPI, so it cannot install a published zerv in place of the wheel.
