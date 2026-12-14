# 07: Owner sitting 1: npm setup and the prerelease label

Status: resolved

**What to do:** Do all of these in one sitting, in this order. The CI npm job is already built, so the 2-day window for a new trusted publisher is safe.

1. **H1.** On npmjs.com, go to `zerv-version` → Settings → Trusted publishing. Check whether a package can hold two GitHub publishers (`ci.yml` and `cd.yml`). Record "two or more" or "one".
2. **H2.** Run the 8 commands the agent hands over. Each one is `npm publish --access public` in a prepared Platform package Placeholder folder (version `0.0.0`, exact `repository.url`, no binary), and each needs the 2FA prompt.
3. **H3.**
    - **Two or more:** add a trusted publisher to all 9 packages with:
        - GitHub owner `wislertt` (not the npm user `wisl`),
        - repo `wislertt/zerv`,
        - workflows `ci.yml` and `cd.yml`,
        - no environment,
        - Allowed actions including `npm publish`.
    - **One:** skip H3 and H4. Trust goes on `cd.yml` in sitting 2.
4. **H4.** Add the `pre-release` label to the integration PR. This also publishes to TestPyPI.
5. Run `npm deprecate <pkg>@0.0.0 "placeholder"` for all 9 packages. Turn on "Require 2FA and disallow tokens" for all 9. Neither affects trusted publishing.

**Blocked by:** 01, 04

- [x] Before the sitting, the agent generates the 8 Placeholder folders and their commands under a gitignored path, and checks each with `npm pack --dry-run`.
- [x] Afterwards, the agent confirms:
    - `npm view @wisl/zerv-<each>@0.0.0 version` returns `0.0.0` for all 8,
    - all 9 `0.0.0` versions show as deprecated.
- [x] Turn on "Require two-factor authentication and disallow bypass 2fa tokens" for `zerv-version` (deferred, see the last comment).
- [x] Record the H1 answer and the H3 date under `## Comments`.
- [x] N/A (the answer was "two or more"). On "one": mark 04 and 08 `wontfix`. Ticket 10 then needs only 05 and 06. Ticket 09 moves after 10, and ticket 11 waits for 09.

## Comments

### 2026-12-14: Placeholders prepared

The 8 Platform package Placeholder folders are in `.scratch/npm-placeholders/` (gitignored), one per `PLATFORM_TARGETS` entry. Each has a `package.json` (name, version `0.0.0`, description, `Apache-2.0`, `repository.url` `git+https://github.com/wislertt/zerv.git`, the same as the real packages) and a README, and no binary. `npm pack --dry-run` on each packs `README.md` and `package.json` at `0.0.0`. `npm view` returns E404 for all 8 names, so none exists yet. The H2 commands and the follow-up check are in `.scratch/npm-placeholders/COMMANDS.md`.

### 2026-12-14: sitting 1, H1 to H3

- **H1:** two or more. `zerv-version` holds two trusted publishers, `ci.yml` and `cd.yml`.
- **Allowed actions:** `npm publish` on, `npm dist-tag` off. The jobs set the dist-tag with `npm publish --tag`, and never run `npm dist-tag`. npm marks "Allow npm publish" as not recommended and offers staged publishing instead (CI runs `npm stage publish`, a maintainer approves each version). The spec's automated publish needs `npm publish`, so staged publishing stays a possible follow-up.
- **H2:** the owner published the 8 Placeholders. Each upload got `PUT 202`, and the registry served all 8 at `0.0.0` (dist-tag `latest`, `repository.url` `git+https://github.com/wislertt/zerv.git`) about 5 minutes later. `npm view` kept a cached 404 meanwhile, so check fresh packages with `--prefer-online` or the raw registry URL. npm adds a stub `0.0.0-stage` version next to each `0.0.0`.
- **H3 (2026-12-14):** trusted publishers on all 9 packages, GitHub owner `wislertt`, repo `zerv`, workflows `ci.yml` and `cd.yml`, no environment. The ticket first said "user `wisl`", which is the npm user, not the GitHub owner; the owner used `wislertt` from the start.

### 2026-12-14: sitting 1, step 5

- **Deprecate:** the owner ran `npm deprecate <pkg>@0.0.0 "placeholder"` for all 9. `npm view <pkg>@0.0.0 deprecated --prefer-online` returns `placeholder` for all 9, and `npm view @wisl/zerv-<each>@0.0.0 version --prefer-online` returns `0.0.0` for all 8.
- **Publishing access:** npm now words the setting "Require two-factor authentication and disallow bypass 2fa tokens (recommended)". The other choice still lets a granular token with bypass 2FA publish. The owner set it on the 8 Platform packages. Saving it on `zerv-version` got HTTP 429 (rate limit after the burst of approvals), so it stays on the old setting for now. Set it later on the website or with `npm access set mfa=publish zerv-version`. Trusted publishing uses no token, so neither setting affects it.

### 2026-12-14: 2FA on `zerv-version`

The owner turned on "Require two-factor authentication and disallow bypass 2fa tokens" for `zerv-version`, so all 9 packages now have it. Not checked from here: `npm access get mfa` needs an npm login.
