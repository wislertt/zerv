# Wheel install

## Sub-features

- `uv tool install`, `uvx` and `pip install` each give a working `zerv`.
- `python -m zerv` and the Python functions work from the wheel.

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

## Gotchas

- `--no-index` keeps `pip` off PyPI, so it cannot install a published zerv in place of the wheel.
