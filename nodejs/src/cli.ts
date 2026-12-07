#!/usr/bin/env node
import { spawnSync } from "node:child_process"

import { ZervError } from "./errors.js"
import { findZervBin } from "./find-zerv-bin.js"

function main(): number {
    let binary: string
    try {
        binary = findZervBin()
    } catch (error) {
        if (error instanceof ZervError) {
            process.stderr.write(`zerv-version: ${error.kind}: ${error.message}\n`)
            return 1
        }
        throw error
    }
    const result = spawnSync(binary, process.argv.slice(2), { stdio: "inherit" })
    if (result.error) {
        process.stderr.write(`zerv-version: failed to run ${binary}: ${result.error.message}\n`)
        return 1
    }
    if (result.signal) {
        process.kill(process.pid, result.signal)
    }
    return result.status ?? 1
}

process.exitCode = main()
