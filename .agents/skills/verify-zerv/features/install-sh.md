# install.sh

## Sub-features

- With no argument it installs the latest GitHub release.
- With a version argument it installs that release.
- With a version that does not exist it fails, keeps the installed binary and leaves no temporary file. When the version has no leading `v`, the error says to add it.
- With no network it fails the same way.
- When `~/.local/bin/zerv` is a symlink, dangling or not, it replaces the link and leaves the file it points to alone. When it is a directory, or a link to one, it stops and downloads nothing.
- On an unsupported platform it stops with `Unsupported platform` and downloads nothing.
- With no argument and GitHub's API rate limit reached, it stops, names the limit and says how to pass a version.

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

A named version, then a missing one, one without its `v`, no network and an unsupported platform:

```bash
. "$RUN/env.sh"
sh="$RUN/src/scripts/install.sh"
bin="$RUN/home/.local/bin/zerv"
rm -f "$bin"
HOME="$RUN/home" bash "$sh" v0.8.29
test "$("$bin" --version)" = "zerv 0.8.29"
fails() {
    if out="$(HOME="$RUN/home" "$@" 2>&1)"; then echo "passed: $*" >&2; exit 1; fi
    test "$("$bin" --version)" = "zerv 0.8.29"
    test "$(ls -A "$RUN/home/.local/bin")" = zerv
}
fails bash "$sh" "v$ZERV_EXPECTED"
echo "$out" | grep "Failed to download"
fails bash "$sh" 0.8.29
echo "$out" | grep "try v0.8.29"
fails env https_proxy=http://127.0.0.1:9 bash "$sh" v0.8.29
echo "$out" | grep "Failed to download"
fails env https_proxy=http://127.0.0.1:9 bash "$sh"
echo "$out" | grep "Could not find the latest version"
mkdir -p "$RUN/fake-uname"
printf '%s\n' '#!/bin/sh' 'echo Plan9' >"$RUN/fake-uname/uname"
chmod +x "$RUN/fake-uname/uname"
fails env PATH="$RUN/fake-uname:$PATH" bash "$sh" v0.8.29
test "$out" = "Unsupported platform: Plan9"
```

Pass: exit 0.

An installed `zerv` that is a symlink, then a dangling one, then a directory, then a link to one:

```bash
. "$RUN/env.sh"
sh="$RUN/src/scripts/install.sh"
bin="$RUN/home/.local/bin/zerv"
rm -f "$bin"; mkdir -p "$RUN/home/.local/bin" "$RUN/home/linked"
echo old >"$RUN/home/linked/zerv"
ln -s ../../linked/zerv "$bin"
HOME="$RUN/home" bash "$sh" v0.8.29
test ! -L "$bin"
test "$("$bin" --version)" = "zerv 0.8.29"
test "$(cat "$RUN/home/linked/zerv")" = old
rm "$bin"; ln -s ../../gone/zerv "$bin"
HOME="$RUN/home" bash "$sh" v0.8.29
test ! -L "$bin"
test "$("$bin" --version)" = "zerv 0.8.29"
test ! -e "$RUN/home/gone"
refuses() {
    if out="$(HOME="$RUN/home" bash "$sh" v0.8.29 2>&1)"; then echo "installed into a directory" >&2; exit 1; fi
    echo "$out" | grep "is a directory"
}
rm "$bin"; mkdir "$bin"
refuses
rmdir "$bin"; ln -s ../../linked "$bin"
refuses
rm "$bin"
```

Pass: exit 0.

The rate limit, with a stand-in `curl` that gives GitHub's answer:

```bash
. "$RUN/env.sh"
sh="$RUN/src/scripts/install.sh"
bin="$RUN/home/.local/bin/zerv"
rm -f "$bin"; mkdir -p "$RUN/fake-curl"
printf '%s\n' '#!/bin/sh' "echo '{\"message\": \"API rate limit exceeded for 192.0.2.1.\"}'" >"$RUN/fake-curl/curl"
chmod +x "$RUN/fake-curl/curl"
if out="$(HOME="$RUN/home" PATH="$RUN/fake-curl:$PATH" bash "$sh" 2>&1)"; then echo "went on with no version" >&2; exit 1; fi
echo "$out" | grep "rate limit is reached"
echo "$out" | grep "bash -s vX.X.X"
test ! -e "$bin"
```

Pass: exit 0.

## Gotchas

- The script writes to `$HOME/.local/bin`: keep the `HOME=` prefix, or it replaces the user's own zerv.
- `GitHub's API rate limit is reached` in the first block means GitHub's anonymous limit (`curl -s https://api.github.com/rate_limit`): an environment limit, not a defect. Only the first block calls the API.
