import assert from "node:assert/strict"
import { afterEach, beforeEach, describe, mock, test } from "node:test"

import { render, renderSync, version, versionSync, ZervError } from "zerv-version"

import { stripErrorLine } from "../src/errors.ts"
import { forms } from "./helpers.ts"

const LOG_ENV_VARS = ["RUST_LOG", "ZERV_FORCE_RUST_LOG_OFF"] as const
const ERROR_LINE = '{"kind":"InvalidVersion","message":"bad"}'

describe("stripErrorLine", () => {
    const cases: [string, string, string][] = [
        ["logs and JSON error line", `DEBUG one\nDEBUG two\n${ERROR_LINE}\n`, "DEBUG one\nDEBUG two\n"],
        ["only JSON error line", `${ERROR_LINE}\n`, ""],
        ["logs without JSON error line", "DEBUG one\nDEBUG two\n", "DEBUG one\nDEBUG two\n"],
        ["last line JSON without kind", 'DEBUG one\n{"message":"x"}\n', 'DEBUG one\n{"message":"x"}\n'],
        ["empty", "", ""],
    ]
    for (const [name, stderr, expected] of cases) {
        test(name, () => {
            assert.equal(stripErrorLine(stderr), expected)
        })
    }
})

describe("verbose forwards logs to process.stderr", () => {
    // the child inherits these, and either one can silence its debug logs
    const saved = new Map<string, string | undefined>()
    let written: string[]

    beforeEach(() => {
        for (const name of LOG_ENV_VARS) {
            saved.set(name, process.env[name])
            delete process.env[name]
        }
        written = []
        mock.method(process.stderr, "write", (chunk: string | Uint8Array) => {
            written.push(String(chunk))
            return true
        })
    })

    afterEach(() => {
        mock.restoreAll()
        for (const [name, value] of saved) {
            if (value === undefined) {
                delete process.env[name]
            } else {
                process.env[name] = value
            }
        }
    })

    for (const [form, callVersion] of forms(version, versionSync)) {
        test(`verbose on forwards logs, result unchanged (${form})`, async () => {
            const options = { source: "none" as const, tagVersion: "1.0.0" }
            const result = await callVersion({ ...options, verbose: true })
            const logs = written.join("")
            assert.equal(result, "1.0.0")
            assert.match(logs, /Zerv started with args/)
            assert.match(logs, /verbose: true/)
        })

        test(`verbose off writes nothing (${form})`, async () => {
            const result = await callVersion({ source: "none", tagVersion: "1.0.0" })
            assert.equal(result, "1.0.0")
            assert.deepEqual(written, [])
        })
    }

    for (const [form, callRender] of forms(render, renderSync)) {
        test(`failure with verbose throws ZervError without the JSON line (${form})`, async () => {
            await assert.rejects(callRender("not-a-version", { verbose: true }), (error: unknown) => {
                assert.ok(error instanceof ZervError)
                assert.equal(error.kind, "InvalidVersion")
                assert.match(error.message, /not-a-version/)
                return true
            })
            const logs = written.join("")
            assert.match(logs, /Zerv started with args/)
            assert.doesNotMatch(logs, /"kind"/)
        })
    }
})
