import assert from "node:assert/strict"
import { describe, test } from "node:test"

import { render, type RenderOptions, renderSync, ZervError } from "zerv-version"

import { forms, label } from "./helpers.ts"

const ALL_ARGS: [string, RenderOptions, string][] = [
    // Basic
    ["1.2.3", {}, "1.2.3"],
    // Input format options
    ["1.2.3", { inputFormat: "auto" }, "1.2.3"],
    ["1.2.3", { inputFormat: "semver" }, "1.2.3"],
    ["1.2.3", { inputFormat: "pep440" }, "1.2.3"],
    // Output format options
    ["1.2.3", { outputFormat: "semver" }, "1.2.3"],
    ["1.2.3", { outputFormat: "pep440" }, "1.2.3"],
    // Output prefix
    ["1.2.3", { outputPrefix: "v" }, "v1.2.3"],
    ["1.2.3", { outputPrefix: "release-" }, "release-1.2.3"],
    // Output template
    ["1.2.3", { outputTemplate: "v{{major}}" }, "v1"],
    ["1.2.3", { outputTemplate: "{{major}}.{{minor}}" }, "1.2"],
]

const FORMAT_CONVERSION: [string, "semver" | "pep440", string][] = [
    // SemVer to PEP440
    ["1.2.3", "pep440", "1.2.3"],
    ["1.2.3-alpha.1", "pep440", "1.2.3a1"],
    ["1.2.3-beta.2", "pep440", "1.2.3b2"],
    ["1.2.3-rc.3", "pep440", "1.2.3rc3"],
    ["1.2.3-post.1", "pep440", "1.2.3.post1"],
    // PEP440 to SemVer
    ["1.2.3a1", "semver", "1.2.3-alpha.1"],
    ["1.2.3b2", "semver", "1.2.3-beta.2"],
    ["1.2.3rc3", "semver", "1.2.3-rc.3"],
    ["1.2.3.post1", "semver", "1.2.3-post.1"],
]

for (const [form, call] of forms(render, renderSync)) {
    describe(`render (${form})`, () => {
        for (const [version, options, expected] of ALL_ARGS) {
            test(`all args ${label(options)}`, async () => {
                assert.equal(await call(version, options), expected)
            })
        }

        for (const [version, outputFormat, expected] of FORMAT_CONVERSION) {
            test(`format conversion ${version} -> ${outputFormat}`, async () => {
                assert.equal(await call(version, { outputFormat }), expected)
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
