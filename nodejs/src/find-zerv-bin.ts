import { statSync } from "node:fs"
import { createRequire } from "node:module"
import { dirname, join } from "node:path"

import { BINARY_NOT_FOUND_KIND, ZervError } from "./errors.js"
import { hostLibc, platformTarget } from "./platforms.js"

export const ZERV_BIN_ENV = "ZERV_BIN"

function isFile(path: string): boolean {
    return statSync(path, { throwIfNoEntry: false })?.isFile() ?? false
}

function fromEnv(): string | undefined {
    const path = process.env[ZERV_BIN_ENV]
    if (!path) {
        return undefined
    }
    if (!isFile(path)) {
        throw new ZervError(
            BINARY_NOT_FOUND_KIND,
            `${ZERV_BIN_ENV} is set to ${path}, which is not a file`
        )
    }
    return path
}

const hostTarget = platformTarget(process.platform, process.arch, hostLibc())

function fromPlatformPackage(): string | undefined {
    if (hostTarget === undefined) {
        return undefined
    }
    let manifest: string
    try {
        manifest = createRequire(import.meta.url).resolve(`${hostTarget.packageName}/package.json`)
    } catch {
        return undefined
    }
    const path = join(dirname(manifest), hostTarget.binary)
    return isFile(path) ? path : undefined
}

const resolvers: ReadonlyArray<() => string | undefined> = [fromEnv, fromPlatformPackage]

function notFoundHint(): string {
    if (hostTarget === undefined) {
        return `zerv ships no npm package for this platform: set ${ZERV_BIN_ENV} to its path`
    }
    return `install ${hostTarget.packageName} (an optional dependency of zerv-version) or set ${ZERV_BIN_ENV} to its path`
}

/**
 * Return the path of the zerv binary: `ZERV_BIN` if set, otherwise the binary in the
 * `@wisl/zerv-<platform>-<arch>[-musl]` package matching this host.
 *
 * Throws a `ZervError` with kind `"BinaryNotFound"` if no binary is found.
 */
export function findZervBin(): string {
    for (const resolve of resolvers) {
        const path = resolve()
        if (path !== undefined) {
            return path
        }
    }
    throw new ZervError(
        BINARY_NOT_FOUND_KIND,
        `No zerv binary found for ${process.platform}-${process.arch}: ${notFoundHint()}`
    )
}
