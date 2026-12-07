import json
import os
import re
import shlex
import shutil
import sys
import tempfile
import zipfile
from collections.abc import Iterable
from dataclasses import replace
from pathlib import Path
from typing import Annotated

import typer
from bake import Context, command, console
from bakelib import (
    BaseLibSpace,
    MintlifySpace,
    PreCommitSpace,
    PythonSpace,
    RenovateSpace,
    SecurityGitHubActionsSpace,
    ZervFlowGitHubActionsSpace,
    params,
)
from bakelib.spaces.github_actions import (
    ZERV_CD_VERSIONING,
    ZERV_CI_VERSIONING,
    ZervFlowJob,
    ZervFlowJobs,
    ZervFlowSection,
    ZervFlowWorkflow,
)
from bakelib.spaces.python.pypi import PyPIPublisher as _PyPIPublisher
from bakelib.spaces.rust.crates import CratesPublisher

from bakelib_next import RustSpace
from scripts.codegen import generate
from tests.python.utils import symlink_zerv_to_venv_bin

JS_PACKAGE = Path("npm/zerv-version")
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

SELF_REPO_USES = re.compile(
    r"""^(?P<head>\s*(?:- +)?uses: )["']?wislertt/zerv/(?P<path>[^@\s"']+)@[^\s"']+["']?"""
    r"""(?:[ \t]+#.*)?$""",
    re.MULTILINE,
)


def _call_self_repo(jobs: Iterable[ZervFlowJob]) -> tuple[ZervFlowJob, ...]:
    # zerv tests its shared workflows at the commit under test, not at a released pin
    return tuple(
        replace(job, text=SELF_REPO_USES.sub(r"\g<head>$/\g<path>", job.text)) for job in jobs
    )


def _sh(path: Path) -> str:
    # bake runs string commands through sh, Git Bash's on Windows
    return shlex.quote(path.as_posix())


def _wheel_build_command(target: str | None) -> tuple[str, dict[str, str] | None]:
    cmd = "maturin build --release --strip --out dist/"
    env: dict[str, str] | None = None

    if target:
        cmd += f" --target {target}"

    if target and "-linux-" in target:
        compatibility = "musllinux_1_2" if target.endswith("-musl") else "manylinux_2_17"
        cmd += f" --zig --compatibility {compatibility}"
        # zig comes from the venv's python-zig (maturin[zig]); a system maturin would not see it
        venv_bin = Path(".venv/bin").resolve()
        env = {"PATH": f"{venv_bin}{os.pathsep}{os.environ['PATH']}"}

    return cmd, env


def _build_wheel(ctx: Context, target: str | None) -> None:
    cmd, env = _wheel_build_command(target)
    ctx.run(cmd, env=env)

    if target and "-linux-" in target:
        _check_wheel_glibc(target)


def _extract_wheel_binary() -> Path:
    wheels = list(Path("dist").glob("*.whl"))
    if len(wheels) != 1:
        console.error(f"Expected exactly one wheel in dist/, found: {[w.name for w in wheels]}")
        raise typer.Exit(1)

    with zipfile.ZipFile(wheels[0]) as zf:
        bins = [
            name
            for name in zf.namelist()
            if name.endswith((".data/scripts/zerv", ".data/scripts/zerv.exe"))
        ]
        if len(bins) != 1:
            console.error(f"Expected one bundled binary in {wheels[0].name}, found: {bins}")
            raise typer.Exit(1)
        binary_path = Path("dist") / Path(bins[0]).name
        binary_path.write_bytes(zf.read(bins[0]))

    binary_path.chmod(0o755)
    console.success(f"Extracted {binary_path} from {wheels[0].name}")
    return binary_path


def _check_wheel_glibc(target: str | None) -> None:
    """maturin tags the wheel from --compatibility, not the binary's symbols; enforce the claim."""
    wheels = list(Path("dist").glob("*.whl"))
    if len(wheels) != 1:
        console.error(f"Expected exactly one wheel in dist/, found: {[w.name for w in wheels]}")
        raise typer.Exit(1)

    with zipfile.ZipFile(wheels[0]) as zf:
        # bindings = "bin" places the binary in <pkg>.data/scripts/ (find_bin)
        bins = [
            name
            for name in zf.namelist()
            if name.endswith((".data/scripts/zerv", ".data/scripts/zerv.exe"))
        ]
        if len(bins) != 1:
            console.error(f"Expected one bundled binary in {wheels[0].name}, found: {bins}")
            raise typer.Exit(1)
        binary = zf.read(bins[0])

    text = binary.decode("ascii", errors="ignore")
    versions = {
        tuple(int(part) for part in match.split("."))
        for match in re.findall(r"GLIBC_(\d+(?:\.\d+)*)", text)
    }

    if target and target.endswith("-musl"):
        if versions:
            console.error(
                f"musl wheel {wheels[0].name} must be static but references glibc: "
                f"{sorted(versions)}"
            )
            raise typer.Exit(1)
        console.success(f"{wheels[0].name}: static, no glibc references")
    else:
        highest = max(versions, default=(0,))
        if highest > (2, 17):
            console.error(
                f"{wheels[0].name} claims manylinux_2_17 but binary requires "
                f"glibc {'.'.join(map(str, highest))}"
            )
            raise typer.Exit(1)
        console.success(
            f"{wheels[0].name}: max glibc reference "
            f"{'.'.join(map(str, highest)) if versions else 'none'}"
        )


class PyPIPublisher(_PyPIPublisher):
    """Custom PyPI publisher for zerv that uses maturin instead of uv build."""

    _target: str | None = None

    def _build_for_publish(self, ctx: Context) -> None:
        _build_wheel(ctx, self._target)

        # One designated leg also ships the sdist so non-matrix platforms have a fallback
        if self._target == "x86_64-unknown-linux-gnu":
            ctx.run("maturin sdist --out dist/")


class MyBakebook(
    RustSpace,
    PythonSpace,
    ZervFlowGitHubActionsSpace,
    SecurityGitHubActionsSpace,
    RenovateSpace,
    MintlifySpace,
    PreCommitSpace,
    BaseLibSpace,
):
    bake_manage_content = True
    zerv_flow = ZervFlowJobs(
        ci=ZervFlowWorkflow(
            versioning=_call_self_repo(ZERV_CI_VERSIONING),
            checks=ZervFlowSection(shown=True),
            deploy_with_env=ZervFlowSection(shown=True),
            deploy_without_env=ZervFlowSection(shown=True),
        ),
        cd=ZervFlowWorkflow(
            versioning=_call_self_repo(ZERV_CD_VERSIONING),
            checks=ZervFlowSection(shown=True),
            deploy_with_env=ZervFlowSection(shown=True),
            deploy_without_env=ZervFlowSection(shown=True),
        ),
    )
    zerv_test_native_git: bool = False
    zerv_test_docker: bool = True
    zerv_force_rust_log_off: bool = False
    _target: str | None = None

    def get_publish_registries(self) -> set[str]:
        return set(PyPIPublisher.valid_registries) | set(CratesPublisher.valid_registries)

    def get_publisher(self, registry: str) -> PyPIPublisher | CratesPublisher:
        """Return the appropriate publisher, using custom PyPIPublisher for maturin builds."""
        if registry in PyPIPublisher.valid_registries:
            publisher = PyPIPublisher(registry)
            publisher._target = self._target
            return publisher
        if registry in CratesPublisher.valid_registries:
            return CratesPublisher(registry)

        valid = (*PyPIPublisher.valid_registries, *CratesPublisher.valid_registries)
        console.error(f"Invalid registry: {registry!r}. Expected one of {valid}.")
        raise typer.Exit(1)

    def _update_config(self, **kwargs: bool | None) -> None:
        for key, value in kwargs.items():
            if value is not None:
                setattr(self, key, value)

    @command()
    def test_rust(
        self,
        *,
        zerv_test_native_git: bool | None = None,
        zerv_test_docker: bool | None = None,
        zerv_force_rust_log_off: bool | None = None,
    ):
        self._update_config(
            zerv_test_native_git=zerv_test_native_git,
            zerv_test_docker=zerv_test_docker,
            zerv_force_rust_log_off=zerv_force_rust_log_off,
        )

        env: dict[str, str] = {}
        env["ZERV_TEST_NATIVE_GIT"] = str(self.zerv_test_native_git).lower()
        env["ZERV_TEST_DOCKER"] = str(self.zerv_test_docker).lower()
        env["ZERV_FORCE_RUST_LOG_OFF"] = str(self.zerv_force_rust_log_off).lower()
        env["RUST_BACKTRACE"] = "1"
        env["RUST_LOG"] = "cargo_tarpaulin=off"

        self.ctx.run(
            "cargo tarpaulin "
            "--features test-utils "
            "--out Xml --out Html --out Lcov "
            "--output-dir coverage "
            "--include-tests "
            "--timeout 600 "
            "--exclude-files 'src/main.rs' "
            "--exclude-files '**/tests/**' "
            "--exclude-files 'src/test_utils/git/native.rs' "
            "-- --quiet",
            env=env,
            shell=True,
        )

    @command()
    def test_python(
        self,
        build: Annotated[
            bool, typer.Option("--build", "-b", help="Build before running tests")
        ] = False,
        durations: params.DurationsOption = None,
    ):
        if build:
            self.ctx.run("maturin develop")
            if not self.ctx.dry_run:
                symlink_zerv_to_venv_bin()
        tests_path = ["tests/python", "tests/unit"]
        coverage_path = "python/zerv"
        self._test(
            tests_paths=tests_path,
            coverage_path=coverage_path,
            durations=durations,
        )

    @command(help="Run the npm package's node:test suite against target/debug/zerv")
    def test_js(
        self,
        build: Annotated[
            bool, typer.Option("--build", "-b", help="Build the debug binary before testing")
        ] = False,
    ):
        if build:
            self.ctx.run("cargo build")
        exe = ".exe" if sys.platform == "win32" else ""
        zerv_bin = Path("target") / "debug" / f"zerv{exe}"
        self.ctx.run("npm ci --no-audit --no-fund", cwd=JS_PACKAGE)
        self.ctx.run("npm test", cwd=JS_PACKAGE, env={"ZERV_BIN": str(zerv_bin.resolve())})

    @command(help="Pack zerv-version with the host platform package, install both, run the bin")
    def smoke_js(self):
        exe = ".exe" if sys.platform == "win32" else ""
        zerv_bin = (Path("target") / "debug" / f"zerv{exe}").resolve()
        package = JS_PACKAGE.resolve()
        self.ctx.run("npm run build", cwd=JS_PACKAGE)
        listing = self.ctx.run(
            ["node", "--input-type=module", "-e", JS_PLATFORMS_SNIPPET],
            cwd=JS_PACKAGE,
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

    def test(
        self,
        durations: params.DurationsOption = None,
        zerv_test_native_git: bool | None = None,
        zerv_test_docker: bool | None = None,
        zerv_force_rust_log_off: bool | None = None,
    ) -> None:
        self._update_config(
            zerv_test_native_git=zerv_test_native_git,
            zerv_test_docker=zerv_test_docker,
            zerv_force_rust_log_off=zerv_force_rust_log_off,
        )

        self.test_rust()
        self.test_python(build=True, durations=durations)
        self.test_js(build=True)

    @command(help="Regenerate wrapper option types from `zerv describe-args`")
    def codegen(
        self,
        check: Annotated[
            bool, typer.Option("--check", help="Fail if the committed files are stale")
        ] = False,
    ):
        describe = self.ctx.run(
            "cargo run --quiet -- describe-args", capture_output=True, stream=False
        )
        outputs = generate(describe.stdout)
        for path, content in outputs.items():
            path.write_text(content, encoding="utf-8", newline="\n")

        paths = " ".join(str(path) for path in outputs)
        python_paths = " ".join(str(path) for path in outputs if path.suffix == ".py")
        ts_paths = " ".join(str(path) for path in outputs if path.suffix == ".ts")
        self.ctx.run(f"uv run ruff check --fix --quiet {python_paths}")
        self.ctx.run(f"uv run ruff format --quiet {python_paths}")
        self.ctx.run(f"oxfmt {ts_paths}")
        if not check:
            return

        status = self.ctx.run(f"git status --porcelain -- {paths}", capture_output=True)
        # second porcelain column is the worktree state: staged-but-uncommitted output is fresh
        if any(line[1] != " " for line in status.stdout.splitlines()):
            self.ctx.run(f"git --no-pager diff -- {paths}")
            console.error("Generated wrapper files are stale: run `bake codegen` and commit")
            raise typer.Exit(1)

    @command()
    def open_coverage(self):
        self.ctx.run("open coverage/tarpaulin-report.html")

    @command()
    def extract_mermaid_svgs(self):
        self.ctx.run("./scripts/extract_mermaid_from_markers.sh")

    @command()
    def publish(
        self,
        *,
        registry: Annotated[
            str,
            typer.Option(help="Publish registry (test-pypi, pypi, or crates)"),
        ] = "test-pypi",
        token: params.PublishTokenOption = None,
        version: params.PublishVersionOption = None,
        target: Annotated[
            str | None,
            typer.Option(
                help="Rust target triple (e.g., aarch64-apple-darwin, x86_64-pc-windows-msvc)"
            ),
        ] = None,
    ):
        self._target = target
        return super().publish(registry=registry, token=token, version=version)

    @command(help="Build a release binary for a target triple, extracted from the maturin wheel")
    def build(
        self,
        *,
        target: Annotated[
            str | None,
            typer.Option(
                help="Rust target triple (e.g., aarch64-apple-darwin, x86_64-pc-windows-msvc)"
            ),
        ] = None,
    ):
        shutil.rmtree("dist", ignore_errors=True)
        _build_wheel(self.ctx, target)
        return _extract_wheel_binary()

    def _get_version(self) -> str:
        return self._get_consistent_version((RustSpace, PythonSpace))

    def _pre_publish_setup(self) -> None:
        """Custom pre-publish setup for zerv - handles both Rust and Python."""
        # zerv uses itself for versioning in _version_bump_context, so build and symlink it first
        self.ctx.run("maturin develop")
        if not self.ctx.dry_run:
            symlink_zerv_to_venv_bin()

        # Call BOTH publishers' setup (zerv is multi-lang)
        CratesPublisher._pre_publish_setup(self.ctx)  # removes target/package
        PyPIPublisher._pre_publish_setup(self.ctx)  # removes dist

        # maturin
        for p in Path("python").glob("*.data"):
            if p.is_dir():
                shutil.rmtree(p)


bakebook = MyBakebook()


@bakebook.command()
def uvx_install_zerv_test():
    bakebook.ctx.run(
        "uv tool install zerv-version "
        "--index-url https://test.pypi.org/simple/ "
        "--extra-index-url https://pypi.org/simple "
        "--prerelease allow "
        "--reinstall "
        "--index-strategy unsafe-best-match"
    )
