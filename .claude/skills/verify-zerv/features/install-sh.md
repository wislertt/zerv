# install.sh

## Sub-features

- With no argument it installs the latest GitHub release.
- With a version argument it installs that release.
- With a version that does not exist it fails and leaves no binary.

## How to get to it (user POV)

`curl -sSL https://raw.githubusercontent.com/wislertt/zerv/main/scripts/install.sh | bash`, with `-s -- <tag>` for one version.

## Driving it with a shell

The script under test is the checkout's; the binary it downloads is a published one.

```bash
. "$RUN/env.sh"
sh="$RUN/src/scripts/install.sh"
bin="$RUN/home/.local/bin/zerv"
rm -f "$bin"
HOME="$RUN/home" bash "$sh"
"$bin" --version
```

Pass: exit 0, and it prints the latest release (`gh release view -R wislertt/zerv --json tagName`).

A named version, then a missing one:

```bash
. "$RUN/env.sh"
sh="$RUN/src/scripts/install.sh"
bin="$RUN/home/.local/bin/zerv"
rm -f "$bin"
HOME="$RUN/home" bash "$sh" v0.8.29
test "$("$bin" --version)" = "zerv 0.8.29"
if HOME="$RUN/home" bash "$sh" "v$ZERV_EXPECTED"; then echo "installed a missing version" >&2; exit 1; fi
test ! -e "$bin"
```

Pass: exit 0.

## Gotchas

- The script writes to `$HOME/.local/bin`: keep the `HOME=` prefix, or it replaces the user's own zerv.
- `Installing zerv  for` with no version means GitHub's anonymous rate limit (`curl -s https://api.github.com/rate_limit`): an environment limit, not a defect. Only the first block calls the API.
