import assert from "node:assert/strict"
import { mkdtempSync } from "node:fs"
import { tmpdir } from "node:os"
import { join } from "node:path"
import { describe, test } from "node:test"

import * as zerv from "zerv-version"
import {
    check,
    checkSync,
    flow,
    flowSync,
    render,
    renderSync,
    version,
    versionSync,
    ZervError,
} from "zerv-version"

import { forms, gitRepoWithoutTags } from "./helpers.ts"

function tmpDir(): string {
    return mkdtempSync(join(tmpdir(), "zerv-js-"))
}

async function catchZervError(promise: Promise<string>): Promise<ZervError> {
    try {
        await promise
    } catch (error) {
        assert.ok(error instanceof ZervError, `expected ZervError, got ${String(error)}`)
        return error
    }
    assert.fail("expected a ZervError")
}

test("ZervError is exported and is an Error", () => {
    assert.equal(zerv.ZervError, ZervError)
    assert.ok(new ZervError("Io", "boom") instanceof Error)
})

for (const [form, callVersion] of forms(version, versionSync)) {
    describe(`errors from version (${form})`, () => {
        test("VcsNotFound", async () => {
            const error = await catchZervError(callVersion({ source: "git", repoPath: tmpDir() }))
            assert.equal(error.kind, "VcsNotFound")
            assert.equal(error.message, "VCS not found: Not in a git repository (--source git)")
            assert.ok(error instanceof Error)
        })

        test("caught as Error", async () => {
            await assert.rejects(
                callVersion({ source: "git", repoPath: tmpDir() }),
                (error: unknown) => {
                    return error instanceof Error && /Not in a git repository/.test(error.message)
                }
            )
        })

        test("String(error) carries the message", async () => {
            const error = await catchZervError(callVersion({ source: "git", repoPath: tmpDir() }))
            assert.equal(String(error), `ZervError: ${error.message}`)
        })
    })
}

for (const [form, callFlow] of forms(flow, flowSync)) {
    test(`NoTagsFound (${form})`, async () => {
        const error = await catchZervError(callFlow({ source: "git", repoPath: gitRepoWithoutTags() }))
        assert.equal(error.kind, "NoTagsFound")
        assert.equal(error.message, "No version tags are reachable from HEAD")
    })
}

describe("kind", () => {
    const cases: [string, () => Promise<string>, () => string, string][] = [
        [
            "flow source none with hashBranchLen 0",
            () => flow({ source: "none", tagVersion: "1.0.0", hashBranchLen: 0 }),
            () => flowSync({ source: "none", tagVersion: "1.0.0", hashBranchLen: 0 }),
            "InvalidArgument",
        ],
        [
            "render invalid version",
            () => render("not-a-version"),
            () => renderSync("not-a-version"),
            "InvalidVersion",
        ],
        [
            "check invalid version",
            () => check("not-a-version"),
            () => checkSync("not-a-version"),
            "InvalidVersion",
        ],
        [
            "version stdin not ron",
            () => version({ source: "stdin", stdin: "not ron" }),
            () => versionSync({ source: "stdin", stdin: "not ron" }),
            "StdinError",
        ],
    ]
    for (const [name, callAsync, callSync, kind] of cases) {
        test(`${name} (async)`, async () => {
            assert.equal((await catchZervError(callAsync())).kind, kind)
        })
        test(`${name} (sync)`, () => {
            assert.throws(
                callSync,
                (error: unknown) => error instanceof ZervError && error.kind === kind
            )
        })
    }
})
