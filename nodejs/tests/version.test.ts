import assert from "node:assert/strict"
import { describe, test } from "node:test"

import { version, type VersionOptions, versionSync } from "zerv-version"

import { forms, label, REPO_ROOT } from "./helpers.ts"

const ALL_ARGS: VersionOptions[] = [
    // Basic
    {},
    // Input options
    { source: "git" },
    { inputFormat: "semver" },
    { repoPath: REPO_ROOT },
    // Output options
    { outputFormat: "semver" },
    { outputTemplate: "{version}" },
    { outputPrefix: "v" },
    // Schema options
    { schema: "standard" },
    // VCS override options
    { tagVersion: "v1.0.0" },
    { distance: 5 },
    { dirty: true },
    { noDirty: true },
    { clean: true },
    // bumped* need context
    { tagVersion: "v1.0.0", bumpedBranch: "main" },
    { tagVersion: "v1.0.0", bumpedCommitHash: "abc123" },
    { tagVersion: "v1.0.0", bumpedTimestamp: 1234567890 },
    // Version component override options
    { major: 1 },
    { minor: 1 },
    { patch: 1 },
    { epoch: 1 },
    { post: 1 },
    // Version-specific override options
    { dev: 1 },
    { preReleaseLabel: "alpha" },
    { preReleaseNum: 1 },
    // Schema component override options (need index=value format)
    { core: "0=1" },
    { extraCore: "0=0" },
    // build override requires stdin with actual content - skip
    // Field-based bump options
    { bumpMajor: 1 },
    { bumpMinor: 1 },
    { bumpPatch: 1 },
    { bumpPost: 1 },
    { bumpDev: 1 },
    { bumpPreReleaseNum: 1 },
    { bumpEpoch: 1 },
    // bumpPreReleaseLabel uses label name directly
    { bumpPreReleaseLabel: "beta" },
    // Context control options
    { bumpContext: true },
    { noBumpContext: true },
]

const DOC_ZERV_INPUT = `(
    schema: (
        core: [var(Major), var(Minor), var(Patch)],
        extra_core: [],
        build: [],
        precedence_order: [Major, Minor, Patch],
    ),
    vars: (
        major: Some(1),
        minor: Some(2),
        patch: Some(3),
        epoch: None,
        pre_release: None,
        post: None,
        dev: None,
        distance: None,
        dirty: None,
        bumped_branch: None,
        bumped_commit_hash: None,
        bumped_timestamp: None,
        last_branch: None,
        last_commit_hash: None,
        last_timestamp: None,
        last_tag_version: None,
        custom: (),
    ),
)`

for (const [form, call] of forms(version, versionSync)) {
    describe(`version (${form})`, { concurrency: true }, () => {
        for (const options of ALL_ARGS) {
            test(`all args ${label(options)}`, async () => {
                assert.ok(await call(options))
            })
        }

        test("documentation examples", async () => {
            const result = await call({ source: "stdin", stdin: DOC_ZERV_INPUT, outputFormat: "semver" })
            assert.equal(result, "1.2.3")
        })

        test("repeated flag list", async () => {
            assert.equal(
                await call({ source: "none", tagVersion: "1.2.3", core: ["0=7", "1=8"] }),
                "7.8.3"
            )
        })

        test("output prefix starting with a dash", async () => {
            assert.equal(
                await call({ source: "none", tagVersion: "1.2.3", outputPrefix: "-x" }),
                "-x1.2.3"
            )
        })
    })
}
