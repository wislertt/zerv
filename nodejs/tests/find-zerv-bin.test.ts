import assert from "node:assert/strict"
import { execFileSync } from "node:child_process"
import { statSync } from "node:fs"
import { basename } from "node:path"
import { afterEach, beforeEach, describe, test } from "node:test"

import { findZervBin, renderSync, ZervError } from "zerv-version"

import { envWithoutZervBin, fakePlatformPackageRoot } from "./helpers.ts"

const PRINT_ZERV_BIN = 'import { findZervBin } from "zerv-version"; console.log(findZervBin())'

const PRINT_ZERV_BIN_ERROR = `
const { findZervBin } = await import("zerv-version")
try {
    findZervBin()
} catch (error) {
    console.log(error.kind)
}
`

const UNSUPPORTED_PLATFORM_ERROR = `
Object.defineProperty(process, "platform", { value: "aix" })
const { findZervBin } = await import("zerv-version")
try {
    findZervBin()
} catch (error) {
    console.log(\`\${error.kind}: \${error.message}\`)
}
`

const EXE = process.platform === "win32" ? ".exe" : ""

describe("findZervBin", () => {
    let saved: string | undefined

    beforeEach(() => {
        saved = process.env.ZERV_BIN
    })

    afterEach(() => {
        if (saved === undefined) {
            delete process.env.ZERV_BIN
        } else {
            process.env.ZERV_BIN = saved
        }
    })

    test("returns ZERV_BIN", () => {
        assert.ok(saved, "the suite needs ZERV_BIN set to a built zerv binary")
        assert.equal(findZervBin(), saved)
    })

    test("path exists", () => {
        assert.ok(statSync(findZervBin()).isFile())
    })

    test("has the zerv executable name", () => {
        assert.equal(basename(findZervBin()), `zerv${EXE}`)
    })

    test("not found throws ZervError naming the platform and the expected package", () => {
        delete process.env.ZERV_BIN
        assert.throws(findZervBin, (error: unknown) => {
            return (
                error instanceof ZervError &&
                error.kind === "BinaryNotFound" &&
                error.message.includes(`${process.platform}-${process.arch}`) &&
                error.message.includes(`@wisl/zerv-${process.platform}-${process.arch}`)
            )
        })
    })

    test("ZERV_BIN pointing at a missing file throws ZervError", () => {
        process.env.ZERV_BIN = "/nonexistent/path/zerv"
        assert.throws(findZervBin, (error: unknown) => {
            return (
                error instanceof ZervError &&
                error.kind === "BinaryNotFound" &&
                error.message.includes("/nonexistent/path/zerv")
            )
        })
    })

    test("without ZERV_BIN, resolves the installed platform package", () => {
        assert.ok(saved, "the suite needs ZERV_BIN set to a built zerv binary")
        const root = fakePlatformPackageRoot(saved)
        const resolved = execFileSync(
            process.execPath,
            ["--input-type=module", "--eval", PRINT_ZERV_BIN],
            { env: envWithoutZervBin({ NODE_PATH: root }), encoding: "utf8" }
        ).trim()
        assert.ok(resolved.startsWith(root), `${resolved} is not under ${root}`)
        assert.equal(basename(resolved), `zerv${EXE}`)
    })

    test("an installed platform package without its binary is not used", () => {
        const root = fakePlatformPackageRoot()
        const output = execFileSync(
            process.execPath,
            ["--input-type=module", "--eval", PRINT_ZERV_BIN_ERROR],
            { env: envWithoutZervBin({ NODE_PATH: root }), encoding: "utf8" }
        ).trim()
        assert.equal(output, "BinaryNotFound")
    })

    test("unsupported platform without ZERV_BIN asks for ZERV_BIN", () => {
        const output = execFileSync(
            process.execPath,
            ["--input-type=module", "--eval", UNSUPPORTED_PLATFORM_ERROR],
            { env: envWithoutZervBin(), encoding: "utf8" }
        ).trim()
        assert.equal(
            output,
            `BinaryNotFound: No zerv binary found for aix-${process.arch}: ` +
                "zerv ships no npm package for this platform: set ZERV_BIN to its path"
        )
    })

    test("API calls fail with BinaryNotFound when no binary is found", () => {
        delete process.env.ZERV_BIN
        assert.throws(
            () => renderSync("1.2.3"),
            (error: unknown) => error instanceof ZervError && error.kind === "BinaryNotFound"
        )
    })
})
