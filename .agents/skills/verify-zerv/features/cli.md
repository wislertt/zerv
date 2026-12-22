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

Pass: both blocks exit 0. On `feature/login`, one commit after `v1.2.3`:

- `version` prints `1.2.3+feature.login.1.g<hash>`, the same in `semver` and `pep440`.
- `flow` prints `1.2.4-alpha.<n>.post.1+feature.login.1.g<hash>` in `semver` and `1.2.4a<n>.post1+feature.login.1.g<hash>` in `pep440`.
- The template prints `v1.2`, the pipe prints the `pep440` version, and `--output-prefix v` puts `v` before the `semver` flow version.

## Gotchas

- `zerv` reads stdin only when the source is `stdin`: a pipe into it without `--source stdin` is ignored, and the version comes from git.
- `<n>` is a hash of the branch name, so it is the same on every run.
