import assert from "node:assert/strict"
import { afterEach, describe, test } from "node:test"

import { hostLibc, PLATFORM_TARGETS, platformTarget } from "../src/platforms.ts"

describe("platformTarget", () => {
    const cases = [
        ["linux", "x64", "glibc", "@wisl/zerv-linux-x64"],
        ["linux", "arm64", "glibc", "@wisl/zerv-linux-arm64"],
        ["linux", "x64", "musl", "@wisl/zerv-linux-x64-musl"],
        ["linux", "arm64", "musl", "@wisl/zerv-linux-arm64-musl"],
        ["darwin", "x64", undefined, "@wisl/zerv-darwin-x64"],
        ["darwin", "arm64", undefined, "@wisl/zerv-darwin-arm64"],
        ["win32", "x64", undefined, "@wisl/zerv-win32-x64"],
        ["win32", "arm64", undefined, "@wisl/zerv-win32-arm64"],
    ] as const

    for (const [platform, arch, libc, expected] of cases) {
        test(`${platform}-${arch}${libc ? `-${libc}` : ""} maps to ${expected}`, () => {
            assert.equal(platformTarget(platform, arch, libc)?.packageName, expected)
        })
    }

    test("darwin ignores libc", () => {
        assert.equal(platformTarget("darwin", "arm64", "glibc")?.packageName, "@wisl/zerv-darwin-arm64")
    })

    test("linux with unknown libc falls back to glibc", () => {
        assert.equal(platformTarget("linux", "x64", undefined)?.packageName, "@wisl/zerv-linux-x64")
    })

    for (const [platform, arch] of [
        ["linux", "ia32"],
        ["freebsd", "x64"],
        ["win32", "ia32"],
    ] as const) {
        test(`${platform}-${arch} has no package`, () => {
            assert.equal(platformTarget(platform, arch, undefined), undefined)
        })
    }

    test("one target per build-bin rust target", () => {
        assert.deepEqual(PLATFORM_TARGETS.map((target) => target.rustTarget).sort(), [
            "aarch64-apple-darwin",
            "aarch64-pc-windows-msvc",
            "aarch64-unknown-linux-gnu",
            "aarch64-unknown-linux-musl",
            "x86_64-apple-darwin",
            "x86_64-pc-windows-msvc",
            "x86_64-unknown-linux-gnu",
            "x86_64-unknown-linux-musl",
        ])
    })
})

describe("hostLibc", () => {
    const platform = Object.getOwnPropertyDescriptor(process, "platform") as PropertyDescriptor

    function setPlatform(value: string): void {
        Object.defineProperty(process, "platform", { ...platform, value })
    }

    afterEach(() => {
        Object.defineProperty(process, "platform", platform)
    })

    test("is undefined off Linux", () => {
        setPlatform("darwin")
        assert.equal(hostLibc(), undefined)
    })

    for (const [header, expected] of [
        [{ glibcVersionRuntime: "2.39" }, "glibc"],
        [{}, "musl"],
    ] as const) {
        test(`Linux with report header ${JSON.stringify(header)} is ${expected}`, (t) => {
            setPlatform("linux")
            t.mock.method(process.report, "getReport", () => ({ header }))
            assert.equal(hostLibc(), expected)
        })
    }
})
