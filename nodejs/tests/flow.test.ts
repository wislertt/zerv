import assert from "node:assert/strict"
import { describe, test } from "node:test"

import { flow, type FlowOptions, flowSync, ZervError } from "zerv-version"

import { forms, gitRepoWithoutTags, label, REPO_ROOT } from "./helpers.ts"

const ALL_ARGS: FlowOptions[] = [
    // Basic
    {},
    // Input options
    { repoPath: REPO_ROOT },
    { source: "git" },
    { verbose: true },
    { inputFormat: "semver" },
    // Output options
    { outputFormat: "semver" },
    { outputTemplate: "{version}" },
    { outputPrefix: "v" },
    // Pre-release options
    { preReleaseLabel: "alpha" },
    { preReleaseNum: 1 },
    { postMode: "tag" },
    // VCS override options
    // branchRules needs JSON array - skip
    { tagVersion: "v1.0.0" },
    { distance: 5 },
    { dirty: true },
    { noDirty: true },
    { clean: true },
    // bumped* need context
    { tagVersion: "v1.0.0", bumpedBranch: "main" },
    { tagVersion: "v1.0.0", bumpedCommitHash: "abc123" },
    { tagVersion: "v1.0.0", bumpedTimestamp: 1234567890 },
    // Version component overrides
    { major: 1 },
    { minor: 1 },
    { patch: 1 },
    { epoch: 1 },
    { post: 1 },
    { hashBranchLen: 7 },
    // Schema options
    { schema: "standard" },
]

for (const [form, call] of forms(flow, flowSync)) {
    describe(`flow (${form})`, { concurrency: true }, () => {
        for (const options of ALL_ARGS) {
            test(`all args ${label(options)}`, async () => {
                assert.ok(await call(options))
            })
        }

        test("fallbackTagVersion on an untagged repo", async () => {
            const repoPath = gitRepoWithoutTags()
            const result = await call({ source: "git", repoPath, fallbackTagVersion: "0.0.0" })
            assert.ok(result.startsWith("0.0.1-"), result)
        })

        test("no fallbackTagVersion on an untagged repo", async () => {
            await assert.rejects(
                call({ source: "git", repoPath: gitRepoWithoutTags() }),
                (error: unknown) => error instanceof ZervError && error.kind === "NoTagsFound"
            )
        })

        test("output prefix starting with a dash", async () => {
            assert.equal(
                await call({ source: "none", tagVersion: "1.0.0", outputPrefix: "-x" }),
                "-x1.0.0"
            )
        })
    })
}
