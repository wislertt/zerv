import os
import re
import shutil
import zipfile
from pathlib import Path
from typing import Annotated, Any

import typer
from bake import Context, command, console
from bakelib import BaseLibSpace, params
from bakelib.spaces.python.pypi import PyPIPublisher as _PyPIPublisher
from bakelib.spaces.rust.crates import CratesPublisher

from bakelib_next import BunSpace, PythonSpace, RustSpace

DIST = "dist"
SYMLINK_ZERV_TO_VENV_BIN = (
    'uv run --no-sync python -c "from tests.utils import symlink_zerv_to_venv_bin; '
    'symlink_zerv_to_venv_bin()"'
)


def _dist_from(project_dir: str) -> str:
    # maturin runs in the package folder, but the wheels and sdist land in the root's dist/
    return f"{Path(os.path.relpath(DIST, project_dir)).as_posix()}/"


def _wheel_build_command(
    target: str | None, project_dir: str = "."
) -> tuple[str, dict[str, str] | None]:
    cmd = f"maturin build --release --strip --out {_dist_from(project_dir)}"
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


def _build_wheel(ctx: Context, target: str | None, project_dir: str) -> None:
    cmd, env = _wheel_build_command(target, project_dir)
    ctx.run(cmd, env=env, cwd=project_dir)

    if target and "-linux-" in target:
        _check_wheel_glibc(target)


def _extract_wheel_binary() -> Path:
    wheels = list(Path(DIST).glob("*.whl"))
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
        binary_path = Path(DIST) / Path(bins[0]).name
        binary_path.write_bytes(zf.read(bins[0]))

    binary_path.chmod(0o755)
    console.success(f"Extracted {binary_path} from {wheels[0].name}")
    return binary_path


def _check_wheel_glibc(target: str | None) -> None:
    """maturin tags the wheel from --compatibility, not the binary's symbols; enforce the claim."""
    wheels = list(Path(DIST).glob("*.whl"))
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
    _project_dir: str = "."

    def _build_for_publish(self, ctx: Context) -> None:
        _build_wheel(ctx, self._target, self._project_dir)

        # One designated leg also ships the sdist so non-matrix platforms have a fallback
        if self._target == "x86_64-unknown-linux-gnu":
            ctx.run(f"maturin sdist --out {_dist_from(self._project_dir)}", cwd=self._project_dir)


class WheelMixin(RustSpace, PythonSpace, BaseLibSpace):
    _target: str | None = None

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        # registered after the method commands so it keeps its place at the end of `bake --help`
        self.command()(self.uvx_install_zerv_test)

    def uvx_install_zerv_test(self):
        self.ctx.run(
            "uv tool install zerv-version "
            "--index-url https://test.pypi.org/simple/ "
            "--extra-index-url https://pypi.org/simple "
            "--prerelease allow "
            "--reinstall "
            "--index-strategy unsafe-best-match"
        )

    def get_publish_registries(self) -> set[str]:
        return set(PyPIPublisher.valid_registries) | set(CratesPublisher.valid_registries)

    def get_publisher(self, registry: str) -> PyPIPublisher | CratesPublisher:
        """Return the appropriate publisher, using custom PyPIPublisher for maturin builds."""
        if registry in PyPIPublisher.valid_registries:
            publisher = PyPIPublisher(registry)
            publisher._target = self._target
            publisher._project_dir = self.python_project_dir
            return publisher
        if registry in CratesPublisher.valid_registries:
            return CratesPublisher(registry)

        valid = (*PyPIPublisher.valid_registries, *CratesPublisher.valid_registries)
        console.error(f"Invalid registry: {registry!r}. Expected one of {valid}.")
        raise typer.Exit(1)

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
        shutil.rmtree(DIST, ignore_errors=True)
        _build_wheel(self.ctx, target, self.python_project_dir)
        return _extract_wheel_binary()

    def _get_version(self) -> str:
        return self._get_consistent_version((RustSpace, PythonSpace, BunSpace))

    def _pre_publish_setup(self) -> None:
        """Custom pre-publish setup for zerv - handles both Rust and Python."""
        # zerv uses itself for versioning in _version_bump_context, so build and symlink it first
        self._python_run("maturin develop")
        self._python_run(SYMLINK_ZERV_TO_VENV_BIN)

        # Call BOTH publishers' setup (zerv is multi-lang)
        CratesPublisher._pre_publish_setup(self.ctx)  # removes target/package
        PyPIPublisher._pre_publish_setup(self.ctx)  # removes dist

        # maturin
        for p in Path(self.python_project_dir, "src").glob("*.data"):
            if p.is_dir():
                shutil.rmtree(p)
