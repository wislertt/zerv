export const ERROR_FORMAT_ENV = "ZERV_ERROR_FORMAT"
export const ERROR_FORMAT_JSON = "json"
export const UNKNOWN_KIND = "Unknown"
export const BINARY_NOT_FOUND_KIND = "BinaryNotFound"

/**
 * A failed zerv command.
 *
 * `kind` is the name of the Rust `ZervError` variant (such as `"NoTagsFound"`), a stable
 * contract to match on. `message` is the human-readable text, which may change between
 * releases. Two kinds come from the wrapper itself: `"BinaryNotFound"` when no zerv binary
 * can be located, and `"Unknown"` when the binary exited without a JSON error line (for
 * example, a crash).
 */
export class ZervError extends Error {
    readonly kind: string

    constructor(kind: string, message: string) {
        super(message)
        this.name = "ZervError"
        this.kind = kind
    }
}

function lastJsonLine(stderr: string): unknown {
    const lines = stderr.split(/\r?\n/).filter((line) => line.trim() !== "")
    const last = lines.at(-1)
    if (last === undefined) {
        return undefined
    }
    try {
        return JSON.parse(last)
    } catch {
        return undefined
    }
}

export function parseError(stderr: string): ZervError {
    const payload = lastJsonLine(stderr)
    if (typeof payload === "object" && payload !== null && "kind" in payload) {
        const { kind, message } = payload as { kind: unknown; message?: unknown }
        if (typeof kind === "string") {
            return new ZervError(kind, String(message ?? ""))
        }
    }
    return new ZervError(UNKNOWN_KIND, stderr.trim())
}
