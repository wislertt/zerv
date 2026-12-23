import assert from "node:assert/strict"
import childProcess from "node:child_process"
import { mkdtempSync } from "node:fs"
import { syncBuiltinESMExports } from "node:module"
import { tmpdir } from "node:os"
import { join } from "node:path"
import { afterEach, beforeEach, describe, mock, test } from "node:test"

import { flow, flowSync, version, versionSync } from "zerv-version"

import { forms, gitRepoWithoutTags } from "./helpers.ts"

const SAMPLE_ZERV_INPUT = `(
    schema: (
        core: [
            var(Major),
            var(Minor),
            var(Patch),
        ],
        extra_core: [],
        build: [
            var(BumpedBranch),
            var(Distance),
            var(BumpedCommitHashShort),
        ],
        precedence_order: [
            Major,
            Minor,
            Patch,
            Build,
        ],
    ),
    vars: (
        major: Some(1),
        minor: Some(2),
        patch: Some(3),
        epoch: None,
        pre_release: None,
        post: None,
        dev: None,
        distance: Some(5),
        dirty: Some(true),
        bumped_branch: Some("feature/test"),
        bumped_commit_hash: Some("abc123def"),
        bumped_timestamp: Some(1234567890),
        last_branch: None,
        last_commit_hash: Some("abc123def456"),
        last_timestamp: Some(1234567890),
        last_tag_version: Some("v1.2.3"),
        custom: (),
    ),
)`

for (const [form, call] of forms(version, versionSync)) {
    describe(`version stdin (${form})`, () => {
        test("basic", async () => {
            const result = await call({ source: "stdin", stdin: SAMPLE_ZERV_INPUT })
            assert.match(result, /1\.2\.3/)
        })

        test("with output format", async () => {
            const result = await call({
                source: "stdin",
                stdin: SAMPLE_ZERV_INPUT,
                outputFormat: "pep440",
            })
            assert.match(result, /1\.2\.3/)
        })

        test("with schema", async () => {
            assert.ok(await call({ source: "stdin", stdin: SAMPLE_ZERV_INPUT, schema: "calver" }))
        })

        test("pipe between commands", async () => {
            const zervOutput = await call({ tagVersion: "v1.2.3", clean: true, outputFormat: "zerv" })
            const result = await call({ source: "stdin", stdin: zervOutput, schema: "standard" })
            assert.match(result, /1\.2\.3/)
        })

        test("without source is read", async () => {
            assert.equal(
                await call({ stdin: SAMPLE_ZERV_INPUT }),
                await call({ source: "stdin", stdin: SAMPLE_ZERV_INPUT })
            )
        })

        test("with another source keeps that source", async () => {
            const result = await call({
                source: "none",
                stdin: SAMPLE_ZERV_INPUT,
                tagVersion: "7.8.9",
            })
            assert.equal(result, "7.8.9")
        })

        test("empty without source fails", async () => {
            await assert.rejects(async () => call({ stdin: "" }), { kind: "StdinError" })
        })
    })
}

for (const [form, call] of forms(flow, flowSync)) {
    describe(`flow stdin (${form})`, () => {
        test("basic", async () => {
            assert.ok(await call({ source: "stdin", stdin: SAMPLE_ZERV_INPUT }))
        })

        test("with output format", async () => {
            assert.ok(await call({ source: "stdin", stdin: SAMPLE_ZERV_INPUT, outputFormat: "pep440" }))
        })

        test("without source is read", async () => {
            assert.equal(
                await call({ stdin: SAMPLE_ZERV_INPUT }),
                await call({ source: "stdin", stdin: SAMPLE_ZERV_INPUT })
            )
        })

        test("with another source keeps that source", async () => {
            const result = await call({
                source: "none",
                stdin: SAMPLE_ZERV_INPUT,
                tagVersion: "7.8.9",
            })
            assert.equal(result, "7.8.9")
        })

        test("empty without source fails", async () => {
            await assert.rejects(async () => call({ stdin: "" }), { kind: "StdinError" })
        })
    })
}

const UNREAD_STDIN = "x".repeat(8 * 1024 * 1024)

for (const [form, call] of forms(version, versionSync)) {
    describe(`stdin that zerv does not read (${form})`, () => {
        test("returns the result", async () => {
            const options = {
                source: "git",
                repoPath: gitRepoWithoutTags(),
                tagVersion: "7.8.9",
                clean: true,
            } as const
            assert.equal(await call({ ...options, stdin: UNREAD_STDIN }), "7.8.9")
        })

        test("throws zerv's own error", async () => {
            const repoPath = mkdtempSync(join(tmpdir(), "zerv-js-"))
            await assert.rejects(call({ source: "git", repoPath, stdin: UNREAD_STDIN }), {
                name: "ZervError",
                kind: "VcsNotFound",
            })
        })
    })
}

function failStdinWrites(code: string): void {
    const { spawn, spawnSync } = childProcess
    const error = Object.assign(new Error(`write ${code}`), { code })
    mock.method(childProcess, "spawn", (...args: Parameters<typeof spawn>) => {
        const child = spawn(...args)
        child.stdin?.destroy(error)
        return child
    })
    mock.method(childProcess, "spawnSync", (...args: Parameters<typeof spawnSync>) => ({
        ...spawnSync(...args),
        error,
    }))
    syncBuiltinESMExports()
}

for (const [form, call] of forms(version, versionSync)) {
    describe(`stdin write error (${form})`, () => {
        let repoPath: string

        beforeEach(() => {
            repoPath = gitRepoWithoutTags()
        })

        afterEach(() => {
            mock.restoreAll()
            syncBuiltinESMExports()
        })

        // Windows reports a closed pipe as EOF or EPIPE
        for (const code of ["EOF", "EPIPE"]) {
            test(`${code} returns the result`, async () => {
                failStdinWrites(code)
                const options = { source: "git", repoPath, tagVersion: "7.8.9", clean: true } as const
                assert.equal(await call({ ...options, stdin: "unread" }), "7.8.9")
            })

            test(`${code} throws zerv's own error`, async () => {
                failStdinWrites(code)
                const notARepo = mkdtempSync(join(tmpdir(), "zerv-js-"))
                await assert.rejects(call({ source: "git", repoPath: notARepo, stdin: "unread" }), {
                    name: "ZervError",
                    kind: "VcsNotFound",
                })
            })
        }

        test("any other code is thrown", async () => {
            failStdinWrites("EIO")
            await assert.rejects(call({ source: "git", repoPath, stdin: "unread" }), { code: "EIO" })
        })
    })
}
