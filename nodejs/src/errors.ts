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

function lastLine(stderr: string): string | undefined {
    return stderr
        .split(/\r?\n/)
        .filter((line) => line.trim() !== "")
        .at(-1)
}

function errorPayload(line: string): { kind: string; message?: unknown } | undefined {
    let payload: unknown
    try {
        payload = JSON.parse(line)
    } catch {
        return undefined
    }
    if (typeof payload === "object" && payload !== null && "kind" in payload) {
        const { kind, message } = payload as { kind: unknown; message?: unknown }
        if (typeof kind === "string") {
            return { kind, message }
        }
    }
    return undefined
}

export function parseError(stderr: string): ZervError {
    const last = lastLine(stderr)
    const payload = last === undefined ? undefined : errorPayload(last)
    if (payload !== undefined) {
        return new ZervError(payload.kind, String(payload.message ?? ""))
    }
    return new ZervError(UNKNOWN_KIND, stderr.trim())
}

/** The binary's log output without its trailing JSON error line. */
export function stripErrorLine(stderr: string): string {
    const last = lastLine(stderr)
    if (last === undefined || errorPayload(last) === undefined) {
        return stderr
    }
    return stderr.slice(0, stderr.lastIndexOf(last))
}
