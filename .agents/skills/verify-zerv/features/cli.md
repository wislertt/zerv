# CLI

## Sub-features

- `zerv version` and `zerv flow` on a git repo, in `semver`, `pep440`, `zerv` and a template.
- `zerv render` and `zerv check`.
- Zerv RON piped from one command into another.
- With no `source` set to `stdin`, a pipe that stays open does not hang it.
- `source = "stdin"` in `zerv.toml` reads the pipe, and `--source` on the command line wins over it.

## How to get to it (user POV)

`zerv <command>` in a git repo, or with `-C <repo>`.

## Driving it with a shell

```bash
. "$RUN/env.sh" && cd "$RUN/sample"
for c in version flow; do
    for f in semver pep440 zerv; do echo "## $c $f"; zerv $c --output-format $f; done
done
zerv version --output-template 'v{{major}}.{{minor}}'
zerv version --output-format zerv | zerv version --source stdin --output-format pep440
zerv flow -C "$RUN/sample" --output-prefix v
git switch -q main
test "$(zerv version)" = 1.2.3
test "$(zerv flow)" = 1.2.3
git switch -q feature/login
```

```bash
. "$RUN/env.sh"
test "$(zerv render 1.2.3-rc.1 --output-format pep440)" = 1.2.3rc1
test "$(zerv render 1.2.3rc1 --output-format semver)" = 1.2.3-rc.1
zerv render 1.2.3 --output-format zerv
zerv check 1.2.3
zerv check --format pep440 1.2.3rc1
if zerv check not-a-version; then echo "accepted a bad version" >&2; exit 1; fi
```

Pass: both blocks exit 0. On `feature/login`, one commit after `v1.2.3`:

- `version` prints `1.2.3+feature.login.1.g<hash>`, the same in `semver` and `pep440`.
- `flow` prints `1.2.4-alpha.<n>.post.1+feature.login.1.g<hash>` in `semver` and `1.2.4a<n>.post1+feature.login.1.g<hash>` in `pep440`.
- The template prints `v1.2`, the pipe prints the `pep440` version, and `--output-prefix v` puts `v` before the `semver` flow version.

Standard input, first a pipe that stays open and holds nothing, then `source = "stdin"` in `zerv.toml`:

```bash
. "$RUN/env.sh"
rm -f "$RUN/open-pipe"; mkfifo "$RUN/open-pipe"; exec 3<>"$RUN/open-pipe"
unfed() { timeout 60 "$@" <&3 || { echo "exit $?: $*" >&2; kill $$; }; }
want="$(zerv version -C "$RUN/sample")"
cd "$RUN/sample"
test "$(unfed zerv version)" = "$want"
test "$(unfed zerv flow)" = "$(zerv flow)"
test "$(unfed zerv version --source git)" = "$want"
test "$(unfed zerv render 1.2.3)" = 1.2.3
unfed zerv check 1.2.3

rm -rf "$RUN/stdin-config"; git clone -q "$RUN/sample" "$RUN/stdin-config"
cd "$RUN/stdin-config"
echo 'source = "stdin"' >zerv.toml
zerv render 7.8.9 --output-format zerv >"$RUN/7.8.9.ron"
test "$(timeout 60 zerv version <"$RUN/7.8.9.ron")" = 7.8.9
test "$(timeout 60 zerv flow <"$RUN/7.8.9.ron")" = 7.8.9
if out="$(timeout 60 zerv version </dev/null 2>&1)"; then echo "accepted empty input" >&2; exit 1; fi
echo "$out" | grep "Empty input provided"
test "$(unfed zerv version --source git)" = "$want"
test "$(unfed zerv render 1.2.3)" = 1.2.3
unfed zerv check 1.2.3
```

Pass: exit 0. `exit 124: <command>` in the output is a hang: `timeout` stopped a command that was waiting on the pipe, and the helper then stopped the block (exit 143), since `test "$(...)"` drops the exit code of the command inside.

## Gotchas

- `zerv` reads stdin only when the source is `stdin`: a pipe into it without `--source stdin` is ignored, and the version comes from git.
- `<n>` is a hash of the branch name, so it is the same on every run.
