import assert from "node:assert/strict"
import { spawnSync, type SpawnSyncReturns } from "node:child_process"
import { mkdtempSync, readFileSync, writeFileSync } from "node:fs"
import { tmpdir } from "node:os"
import { join } from "node:path"
import { describe, test } from "node:test"
import { fileURLToPath } from "node:url"

import { envWithoutZervBin, fakePlatformPackageRoot } from "./helpers.ts"

const PACKAGE_DIR = fileURLToPath(new URL("..", import.meta.url))
const MANIFEST = JSON.parse(readFileSync(join(PACKAGE_DIR, "package.json"), "utf8")) as {
    bin?: Record<string, string>
    scripts?: Record<string, string>
}
const ZERV_BIN = process.env.ZERV_BIN ?? ""

function binPath(): string {
    const entry = MANIFEST.bin?.zerv
    assert.ok(entry, "package.json has no `zerv` bin entry")
    return join(PACKAGE_DIR, entry)
}

function runCli(
    args: string[],
    options: { input?: string; env?: NodeJS.ProcessEnv } = {}
): SpawnSyncReturns<string> {
    return spawnSync(process.execPath, [binPath(), ...args], {
        encoding: "utf8",
        input: options.input ?? "",
        env: options.env ?? process.env,
    })
}

function runBinary(args: string[], input = ""): SpawnSyncReturns<string> {
    return spawnSync(ZERV_BIN, args, { encoding: "utf8", input })
}

function fakeBinary(content: string, mode: number): string {
    const binary = join(mkdtempSync(join(tmpdir(), "zerv-js-")), "zerv")
    writeFileSync(binary, content, { mode })
    return binary
}

describe("zerv bin", () => {
    for (const args of [["--version"], ["--help"]]) {
        test(`${args.join(" ")} exits 0 with output`, () => {
            const result = runCli(args)
            assert.equal(result.status, 0, `stdout: ${result.stdout}\nstderr: ${result.stderr}`)
            assert.ok(result.stdout.length > 0, "Expected output on stdout")
        })
    }

    test("--version prints the zerv version", () => {
        const result = runCli(["--version"])
        assert.equal(result.status, 0)
        assert.equal(result.stdout, runBinary(["--version"]).stdout)
        assert.match(result.stdout.toLowerCase(), /zerv/)
    })

    test("--help prints usage", () => {
        const result = runCli(["--help"])
        assert.equal(result.status, 0)
        assert.match(result.stdout.toLowerCase(), /usage|help/)
    })

    test("invalid argument forwards the binary's exit code and stderr", () => {
        const args = ["--nonexistent-flag-xyz"]
        const expected = runBinary(args)
        const result = runCli(args)
        assert.notEqual(result.status, 0)
        assert.equal(result.status, expected.status)
        assert.equal(result.stderr, expected.stderr)
    })

    test("forwards stdin", () => {
        const ron = runBinary(["render", "1.2.3-rc.1", "--output-format", "zerv"]).stdout
        const args = ["version", "--source", "stdin", "--output-format", "pep440"]
        const expected = runBinary(args, ron)
        assert.equal(expected.status, 0, expected.stderr)
        assert.equal(expected.stdout.trim(), "1.2.3rc1")
        const result = runCli(args, { input: ron })
        assert.equal(result.status, 0, result.stderr)
        assert.equal(result.stdout, expected.stdout)
    })

    test("runs the installed platform package's binary without ZERV_BIN", () => {
        const root = fakePlatformPackageRoot(ZERV_BIN)
        const result = runCli(["--version"], { env: envWithoutZervBin({ NODE_PATH: root }) })
        assert.equal(result.status, 0, result.stderr)
        assert.equal(result.stdout, runBinary(["--version"]).stdout)
    })

    test("unspawnable binary exits 1 naming it", { skip: process.platform === "win32" }, () => {
        const binary = fakeBinary("", 0o644)
        const result = runCli(["--version"], { env: { ...process.env, ZERV_BIN: binary } })
        assert.equal(result.status, 1)
        assert.ok(result.stderr.includes(`zerv-version: failed to run ${binary}`), result.stderr)
    })

    test("re-raises the binary's signal", { skip: process.platform === "win32" }, () => {
        const binary = fakeBinary("#!/bin/sh\nkill -TERM $$\n", 0o755)
        const result = runCli([], { env: { ...process.env, ZERV_BIN: binary } })
        assert.equal(result.signal, "SIGTERM")
        assert.equal(result.status, null)
    })

    test("missing binary exits 1 naming the expected package", () => {
        const result = runCli(["--version"], { env: envWithoutZervBin() })
        assert.equal(result.status, 1)
        assert.match(result.stderr, /BinaryNotFound|No zerv binary found/)
        assert.ok(result.stderr.includes(`@wisl/zerv-${process.platform}-${process.arch}`))
    })
})

test("ships no install scripts", () => {
    for (const hook of ["preinstall", "install", "postinstall"]) {
        assert.equal(MANIFEST.scripts?.[hook], undefined, `${hook} script present`)
    }
})
