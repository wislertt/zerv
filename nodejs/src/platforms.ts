export type Libc = "glibc" | "musl"

/** One npm platform package, matching one `build-bin` target. */
export interface PlatformTarget {
    readonly packageName: string
    readonly os: string
    readonly cpu: string
    readonly libc?: Libc
    readonly rustTarget: string
    readonly binary: string
}

const SCOPE = "@wisl"

function target(os: string, cpu: string, rustTarget: string, libc?: Libc): PlatformTarget {
    const suffix = libc === "musl" ? "-musl" : ""
    return {
        packageName: `${SCOPE}/zerv-${os}-${cpu}${suffix}`,
        os,
        cpu,
        ...(libc === undefined ? {} : { libc }),
        rustTarget,
        binary: os === "win32" ? "zerv.exe" : "zerv",
    }
}

export const PLATFORM_TARGETS: readonly PlatformTarget[] = [
    target("linux", "x64", "x86_64-unknown-linux-gnu", "glibc"),
    target("linux", "arm64", "aarch64-unknown-linux-gnu", "glibc"),
    target("linux", "x64", "x86_64-unknown-linux-musl", "musl"),
    target("linux", "arm64", "aarch64-unknown-linux-musl", "musl"),
    target("darwin", "x64", "x86_64-apple-darwin"),
    target("darwin", "arm64", "aarch64-apple-darwin"),
    target("win32", "x64", "x86_64-pc-windows-msvc"),
    target("win32", "arm64", "aarch64-pc-windows-msvc"),
]

/** The platform package for an OS, CPU and libc (`undefined` libc on Linux means glibc). */
export function platformTarget(
    os: string,
    cpu: string,
    libc: Libc | undefined
): PlatformTarget | undefined {
    const wantedLibc = os === "linux" ? (libc ?? "glibc") : undefined
    return PLATFORM_TARGETS.find(
        (candidate) => candidate.os === os && candidate.cpu === cpu && candidate.libc === wantedLibc
    )
}

/** The C library of this Linux host: musl when Node reports no glibc runtime. */
export function hostLibc(): Libc | undefined {
    if (process.platform !== "linux") {
        return undefined
    }
    const report = process.report.getReport() as { header?: { glibcVersionRuntime?: string } }
    return report.header?.glibcVersionRuntime ? "glibc" : "musl"
}
