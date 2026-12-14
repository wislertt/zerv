import assert from "node:assert/strict"
import { describe, test } from "node:test"

import { check, checkSync, flow, render, version, versionSync, ZervError } from "zerv-version"

describe("javascript api page", () => {
    test("async example", async () => {
        const v = await version({
            source: "none",
            tagVersion: "v1.2.3",
            distance: 3,
            bumpedBranch: "main",
            bumpedCommitHash: "abc1234",
        })
        assert.equal(v, "1.2.3+main.3.abc1234")
    })

    test("sync example", () => {
        const v = versionSync({ source: "none", tagVersion: "1.2.3", bumpMinor: 1 })
        assert.equal(v, "1.3.0")
    })

    test("flow example", async () => {
        const v = await flow({
            source: "none",
            tagVersion: "1.0.0",
            distance: 2,
            bumpedBranch: "feature/login",
            bumpedCommitHash: "abc1234",
            schema: "standard-base-prerelease-post",
        })
        assert.equal(v, "1.0.1-alpha.15096.post.2")
    })

    test("check example", async () => {
        const report = await check("1.2.3-rc.2")
        assert.equal(
            report,
            "Version: 1.2.3-rc.2\n" +
                "✓ Valid PEP440 format (normalized: 1.2.3rc2)\n" +
                "✓ Valid SemVer format"
        )
    })

    test("render example", async () => {
        const v = await render("1.2.3-alpha.1", { outputFormat: "pep440" })
        assert.equal(v, "1.2.3a1")
    })

    test("error example", () => {
        try {
            checkSync("invalid", { format: "semver" })
            assert.fail("expected a ZervError")
        } catch (error) {
            if (!(error instanceof ZervError)) throw error
            assert.equal(error.kind, "InvalidVersion")
            assert.equal(error.message, "Invalid version: invalid - Invalid SemVer format")
        }
    })
})
