<!-- managed by bakefile; run `bake mc view <path>` to see what you may edit -->

# CODING_STANDARDS.md

Mechanical rules live in the automated checks (`bake lint --all-tiers`). This file holds the judgement calls.

- In an integration test, call `TestCommand::run_with_stdin()`; reach for the builder only to check a failure, stderr or several assertions. The default reads in one line.
- In a docs example, show real output (an actual 7-character hash, not `{hex}`), and change the test first, then the doc to match. A reader copies what the doc shows.

## Comments

- A comment is one line, and only for a non-obvious why.
- A review checks every comment the diff adds against `docs/agents/pstack/comment-sicko.md` and reports each one that fails.
- A constraint comment says `do not remove`, `do not change wording`, or `talk to X before changing`. Keep it only when its rule is about something we cannot change. Otherwise offer the cheapest type, runtime check, test, or CI lint that enforces the rule, and wait for approval. If approved, encode the rule, then delete the comment. If not, delete the comment and report the constraint as open.
- `TODO`, `WAITING` and `SOMEDAY` comments stay. They override `comment-sicko.md`. Each names the work concisely in the form `MARKER(fields): text`, with any date as `YYYY-MM-DD`.
- `TODO` may name an owner, a date or both: `TODO(owner, 2027-03-01): text`.
- `WAITING` must name a revisit date and should link what it waits on: `WAITING(2027-03-01): drop the flag once https://github.com/org/repo/pull/123 ships`.
- `SOMEDAY` carries no commitment and may name an owner: `SOMEDAY(owner): text`.

## Prose

- One name per thing. One idea per sentence. Name the mechanism or the number.
- A review checks the prose the diff adds (docs, commit messages, PR bodies, tickets) against `docs/agents/pstack/unslop.md` and reports each line that fails.
