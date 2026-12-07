import { execFileSync } from "node:child_process"
import { copyFileSync, mkdirSync, mkdtempSync, realpathSync, writeFileSync } from "node:fs"
import { tmpdir } from "node:os"
import { join } from "node:path"
import { fileURLToPath } from "node:url"

import { hostLibc, platformTarget } from "../src/platforms.ts"

export const REPO_ROOT = fileURLToPath(new URL("../..", import.meta.url))

export type Form<A extends unknown[]> = readonly [name: string, call: (...args: A) => Promise<string>]

/** The async and sync forms of one API function, both awaitable so a test runs against each. */
export function forms<A extends unknown[]>(
    asyncFn: (...args: A) => Promise<string>,
    syncFn: (...args: A) => string
): Form<A>[] {
    return [
        ["async", asyncFn],
        ["sync", async (...args: A) => syncFn(...args)],
    ]
}

export function label(value: unknown): string {
    return JSON.stringify(value)
}

/**
 * A `node_modules`-style directory holding the host's platform package, with `binary` copied
 * in as its zerv executable. Put it on `NODE_PATH` so `zerv-version` resolves it.
 */
export function fakePlatformPackageRoot(binary?: string): string {
    const target = platformTarget(process.platform, process.arch, hostLibc())
    if (target === undefined) {
        throw new Error(`no platform package for ${process.platform}-${process.arch}`)
    }
    const root = realpathSync(mkdtempSync(join(tmpdir(), "zerv-js-platform-")))
    const packageDir = join(root, ...target.packageName.split("/"))
    mkdirSync(packageDir, { recursive: true })
    writeFileSync(
        join(packageDir, "package.json"),
        JSON.stringify({ name: target.packageName, version: "0.0.0" })
    )
    if (binary !== undefined) {
        copyFileSync(binary, join(packageDir, target.binary))
    }
    return root
}

/** The environment without `ZERV_BIN`, plus `extra`. */
export function envWithoutZervBin(extra: Record<string, string> = {}): NodeJS.ProcessEnv {
    const { ZERV_BIN: _, ...rest } = process.env
    return { ...rest, ...extra }
}

/** A fresh git repo with one commit and no tags. */
export function gitRepoWithoutTags(): string {
    const path = mkdtempSync(join(tmpdir(), "zerv-js-"))
    execFileSync("git", ["init", "-q"], { cwd: path })
    execFileSync(
        "git",
        ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "init"],
        { cwd: path }
    )
    return path
}
