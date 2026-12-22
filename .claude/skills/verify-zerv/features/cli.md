# CLI

## Sub-features

- `zerv version` and `zerv flow` on a git repo, in `semver`, `pep440`, `zerv` and a template.
- `zerv render` and `zerv check`.
- Zerv RON piped from one command into another.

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
