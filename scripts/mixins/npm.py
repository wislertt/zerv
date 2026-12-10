import json
import shlex
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Annotated

import typer
from bake import bake_settings, command, console
from bakelib import BunSpace
from bakelib.spaces.node.space import IGNORE_SCRIPTS

JS_LCOV = "coverage/lcov.info"

JS_PLATFORMS_SNIPPET = """
const p = await import("./dist/platforms.js")
const asset = (t) => `zerv-${t.rustTarget}${t.os === "win32" ? ".exe" : ""}`
const host = p.platformTarget(process.platform, process.arch, p.hostLibc())
if (!host) throw new Error(`no platform package for ${process.platform}-${process.arch}`)
console.log(JSON.stringify({
    host: { ...host, asset: asset(host) },
    assets: p.PLATFORM_TARGETS.map(asset),
}))
"""


def _normalize_lcov(lcov: Path, package: Path) -> None:
    # node writes paths relative to the package; Codecov needs them relative to the repo root
    lines: list[str] = []
    shebang = dropped = False
    for line in lcov.read_text().splitlines():
        if line.startswith("SF:"):
            source = package / line[3:]
            shebang = source.read_text().startswith("#!")
            dropped = False
            line = f"SF:{source.as_posix()}"
        elif shebang and line == "DA:1,0":
            # V8 reports a shebang line as unexecuted code
            dropped = True
            continue
        elif dropped and line.startswith("LF:"):
            line = f"LF:{int(line[3:]) - 1}"
        lines.append(line)
    lcov.write_text("\n".join(lines) + "\n")


def _debug_zerv_bin() -> Path:
    exe = ".exe" if sys.platform == "win32" else ""
    return (Path("target") / "debug" / f"zerv{exe}").resolve()


def _sh(path: Path) -> str:
    # bake runs string commands through sh, Git Bash's on Windows
    return shlex.quote(path.as_posix())


class NpmMixin(BunSpace):
    @command(help="Run the npm package's node:test suite with coverage against target/debug/zerv")
    def test_js(
        self,
        build: Annotated[
            bool, typer.Option("--build", "-b", help="Build the debug binary before testing")
        ] = False,
    ):
        if build:
            self.ctx.run("cargo build")
        install = self._bun_install()
        self.ctx.run(f"{install} {IGNORE_SCRIPTS}" if bake_settings.ci else install)
        lcov = Path(self.node_project_dir) / JS_LCOV
        lcov.parent.mkdir(parents=True, exist_ok=True)
        self._node_run("bun run test:coverage", env={"ZERV_BIN": str(_debug_zerv_bin())})
        if not self.ctx.dry_run:
            _normalize_lcov(lcov, Path(self.node_project_dir))

    @command(help="Pack zerv-version with the host platform package, install both, run the bin")
    def smoke_js(self):
        zerv_bin = _debug_zerv_bin()
        package = Path(self.node_project_dir).resolve()
        self._node_run("bun run build")
        listing = self.ctx.run(
            ["node", "--input-type=module", "-e", JS_PLATFORMS_SNIPPET],
            cwd=package,
            capture_output=True,
            stream=False,
        )
        if self.ctx.dry_run:
            return
        platforms = json.loads(listing.stdout)
        target = platforms["host"]
        with tempfile.TemporaryDirectory(prefix="zerv-npm-smoke-") as tmp:
            work = Path(tmp)
            binaries, main, packages, project = (
                work / name for name in ("bins", "main", "packages", "project")
            )
            for directory in (binaries, main, project):
                directory.mkdir()
            # the script needs every target's asset; only the host's is real
            for name in platforms["assets"]:
                (binaries / name).write_bytes(b"")
            shutil.copy2(zerv_bin, binaries / target["asset"])
            shutil.copy2(package / "package.json", main / "package.json")
            shutil.copytree(package / "dist", main / "dist")

            version = "0.0.0-smoke.1"
            self.ctx.run(
                [
                    "node",
                    str(package / "scripts" / "platform-packages.ts"),
                    "--binaries",
                    str(binaries),
                    "--out",
                    str(packages),
                    "--version",
                    version,
                    "--main-package",
                    str(main),
                ]
            )
            host_dir = packages / target["packageName"].split("/")[-1]
            tarballs = work / "tarballs"
            tarballs.mkdir()
            self.ctx.run(
                f"npm pack {_sh(main)} {_sh(host_dir)} --pack-destination {_sh(tarballs)}",
                cwd=work,
            )
            self.ctx.run("npm init -y", cwd=project)
            packed = " ".join(_sh(path) for path in sorted(tarballs.glob("*.tgz")))
            self.ctx.run(f"npm install --no-audit --no-fund {packed}", cwd=project)
            result = self.ctx.run(
                "npx --no-install zerv --version", cwd=project, capture_output=True
            )
            if not result.stdout.startswith("zerv "):
                console.error(f"Unexpected `npx zerv --version` output: {result.stdout!r}")
                raise typer.Exit(1)
            console.success(f"npx zerv --version: {result.stdout.strip()}")
