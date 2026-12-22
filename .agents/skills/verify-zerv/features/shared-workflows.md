# Shared workflows

## Sub-features

Other repos call the 11 files `.github/workflows/shared-*.yml`. Nine have a test, run by `ci.yml` except the one for `pr-unlock`, which has its own trigger. "On a label" means the job locks nothing until the pull request has a `deploy-*` label.

| `shared-<name>.yml`           | Test, `test-shared-<name>.yml`                                               | On a pull request                                                 | After the merge (`cd.yml`)                           |
| ----------------------------- | ---------------------------------------------------------------------------- | ----------------------------------------------------------------- | ---------------------------------------------------- |
| `affected-projects`           | `affected-projects`                                                          | yes                                                               | yes                                                  |
| `check-marker`                | `check-marker`                                                               | yes                                                               | yes                                                  |
| `check-pr-label-and-branch`   | `pr-label-checks`                                                            | yes                                                               | yes                                                  |
| `check-pr-labels-with-prefix` | `pr-label-checks`                                                            | yes                                                               | yes                                                  |
| `semantic-release`            | `semantic-release`                                                           | yes, except finding a new release (`f5`)                          | yes, with `f5`; then `cd.yml` makes the real release |
| `lock`                        | `lock`, `lock-contract` (from `zerv-sandbox`), `global-lock`, `service-lock` | the first two when a lock file changed; the last two on a label   | the same gate; the last two always                   |
| `unlock`                      | `lock`, `lock-contract`, `global-lock`, `service-lock`                       | the first two when a lock file changed; the last two never unlock | the same gate; the last two always                   |
| `aggregate-lock-results`      | `lock`, `global-lock`                                                        | `lock` when a lock file changed; `global-lock` on a label         | the same gate; `global-lock` always                  |
| `pr-unlock`                   | `pr-unlock`, which asserts nothing                                           | when a label is removed or the pull request closes                | no                                                   |
| `zerv-versioning`             | none                                                                         | used by `ci.yml`, output not checked                              | used by `cd.yml`                                     |
| `create-tags`                 | none                                                                         | skipped, except on a release candidate                            | used by `cd.yml` when it releases                    |

The lock files are those in the `grep` of the `changes` job in `test-shared.yml`.

## How to get to it (user POV)

A job in another repo with `uses: wislertt/zerv/.github/workflows/shared-<name>.yml@<ref>`.

## Driving it with gh

These blocks only read. They need no run folder: run them from the checkout, with the branch pushed and its pull request open.

What callers see, against `main`:

```bash
git fetch --quiet origin main
.agents/skills/verify-zerv/scripts/shared-interface-diff
```

Pass: `same:` for each file the branch does not mean to change. The diff covers triggers, inputs, outputs and the steps behind them, permissions, concurrency, job names and environments, and which secrets and variables are read. It cannot see changed behaviour inside a step, so read the diff of the steps too. A removed or renamed input or output, a new required input or secret, a changed default, a wider permission or a newly read secret breaks callers: the release notes name it.

The test results for the head commit:

```bash
sha=$(git rev-parse HEAD)
run=$(gh run list -R wislertt/zerv --workflow ci.yml --commit "$sha" --event pull_request --limit 1 --json databaseId --jq '.[0].databaseId // empty')
test -n "$run"
gh run view "$run" -R wislertt/zerv --json status,conclusion,url,jobs --jq '
  "\(.status) \(.conclusion) \(.url)",
  (.jobs[] | select(.name | test("^(test-shared|zerv-versioning|tag-pre-release)")) | "\(.conclusion)\t\(.name)")'
```

Pass: `success` on the line of each workflow the branch changes. `skipped` is not a pass.

- `affected-projects`, `check-marker`, `pr-label-checks`, `semantic-release`: `test-shared / <test> / verify`.
- `lock`, `unlock`, `aggregate-lock-results`: `test-shared / lock-poll / test-shared-lock` and `test-shared / lock-contract / contract`.
- `zerv-versioning`: `zerv-versioning / zerv-versioning`, then the versions it printed, with the block below.

The versions in the job's log, which `gh run view --log` refuses to show until the whole run ends:

```bash
sha=$(git rev-parse HEAD)
run=$(gh run list -R wislertt/zerv --workflow ci.yml --commit "$sha" --event pull_request --limit 1 --json databaseId --jq '.[0].databaseId // empty')
test -n "$run"
job=$(gh run view "$run" -R wislertt/zerv --json jobs --jq '.jobs[] | select(.name == "zerv-versioning / zerv-versioning" and .status == "completed") | .databaseId')
test -n "$job"
log=$(gh api --allow-escape-sequences "repos/wislertt/zerv/actions/jobs/$job/logs")
echo "$log" | grep -E 'Z   "[a-z0-9_]+": "[^"-][^"]*",?$'
```

Pass: exit 0, and one line for each of `semver`, `pep440`, `docker_tag` and the `v_*` outputs, all of the same version. When `test -n "$job"` fails, the job has not ended yet.

## Running a test on the branch beforehand

Each of these writes to GitHub: ask the user first.

- **Lock tests that were skipped, or a branch with no pull request**: `gh workflow run test-shared.yml -R wislertt/zerv --ref <branch>` runs every test under `test-shared`, the lock ones included (20 to 40 minutes).
    - In zerv it makes lock branches under `test/` and `hotfix/`, `global-branch-deploy-lock`, `queue-test-bed`, `queue-state-log`, `expected-fail-ref-*` and extra workflow runs. Its last job deletes the branches; some runs stay in the history.
    - In `wislertt/zerv-sandbox` it force-pushes `main`, and makes and deletes `zerv-ci/semantic-release-*` branches and version tags. `zerv-ci/lock-contract` stays there on purpose.
- **`global-lock`, `service-lock` and `pr-unlock`**: they have no `workflow_dispatch`.
    1. Add the label `deploy-d` to the pull request and rerun its `ci` run (`gh run rerun <run>`), which reads the labels live.
    2. Pass: `success` for `test-shared-global-lock / lock (d) / …` and both `test-shared-service-lock / deploy-dummy-service-<n>-d / lock-…` jobs. `git ls-remote origin 'refs/heads/test/d-*'` lists three lock branches.
    3. Remove the label, which starts `test-shared-pr-unlock`. Pass: the same `git ls-remote` lists nothing.

## Not verifiable before a merge

- `semantic-release`: finding a new release, since the `f5` assertions run only on `main`, and publishing one, since every test is a dry run.
- `create-tags`: the only run on a pull request is a release candidate's, which also publishes to PyPI, npm and crates.io. Do not make one as a test.
- `zerv-versioning`: only its `schema` input is used. `overridden_tag_version`, `branch_rules` and custom output maps are never run.
- `pr-unlock` on close: it runs when the pull request closes.
- `check-marker`: an invalid `override` must fail, and no test covers it.

After the merge, read the `cd.yml` run of the merge commit with the second block, changing the workflow to `cd.yml` and the event to `push`.

## Gotchas

- `test-shared-global-lock / assert-lock-keys` passes with no `deploy-*` label, when nothing was locked.
- `affected-projects` checks only that `scope: affected-only` gives valid JSON, not which projects it picks.
- `shared-zerv-versioning.yml` installs the newest published zerv that is at least 3 days old. A change to the CLI in the same branch is not exercised by it.
- While a pull request has `deploy-d`, its locks stay held. `cd.yml` waits 30 seconds for the same locks and then fails, so remove the label before anything merges.
