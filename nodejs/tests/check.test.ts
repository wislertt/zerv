import assert from "node:assert/strict"
import { describe, test } from "node:test"

import { check, type CheckOptions, checkSync, ZervError } from "zerv-version"

import { forms, label } from "./helpers.ts"

const ALL_ARGS: CheckOptions[] = [
    // Basic
    {},
    // Format options
    { format: "semver" },
    { format: "pep440" },
    // Verbose
    { verbose: true },
]

for (const [form, call] of forms(check, checkSync)) {
    describe(`check (${form})`, () => {
        for (const options of ALL_ARGS) {
            test(`all args ${label(options)}`, async () => {
                assert.ok(await call("1.0.0", options))
            })
        }

        test("a version starting with a dash is positional", async () => {
            await assert.rejects(call("-1.2.3", {}), (error: unknown) => {
                assert.ok(error instanceof ZervError, `expected ZervError, got ${String(error)}`)
                assert.match(error.message, /-1\.2\.3/)
                return true
            })
        })
    })
}
