import tomllib
from collections.abc import Callable
from functools import partial
from pathlib import Path
from typing import Any, ClassVar

from bake import StrOrNoneCompletedProcess, console
from bakelib.spaces.base import LintSteps, UpdateSteps
from bakelib.spaces.rust.space import CARGO_TOML
from bakelib.spaces.rust.space import _cleanup_rustup_temp_dirs as _bakelib_cleanup_rustup_temp_dirs
from bakelib.spaces.rust.space import run_rustup_update as _bakelib_run_rustup_update

from bakelib_next._compat import RustSpaceCompat
from bakelib_next.spaces.base import _LintSpace
from bakelib_next.utils import find_up, in_project_dir, project_cwd

CARGO_LOCK = "Cargo.lock"
TARGET = "target"


def _cleanup_rustup_temp_dirs(*, dry_run: bool = False) -> None:
    if not dry_run:
        _bakelib_cleanup_rustup_temp_dirs()
        return
    rustup_dir = Path.home() / ".rustup"
    for dir_path in (rustup_dir / "tmp", rustup_dir / "downloads"):
        if dir_path.exists():
            console.echo(f"Would remove {dir_path}", highlight=False)


def run_rustup_update(
    run_fn: Callable[..., StrOrNoneCompletedProcess],
    timeout: float = 30,
    max_attempts: int = 5,
    *,
    dry_run: bool = False,
) -> None:
    if not dry_run:
        _bakelib_run_rustup_update(run_fn, timeout=timeout, max_attempts=max_attempts)
        return
    _cleanup_rustup_temp_dirs(dry_run=True)
    run_fn("rustup update", timeout=timeout, stream=False, capture_output=True, check=False)


class RustSpace(RustSpaceCompat, _LintSpace):
    # the crate's folder, relative to the bakebook; "." keeps the crate at the bakebook's root
    rust_project_dir: ClassVar[str] = "."

    def _rust_run(self, cmd: str, **kwargs: Any) -> StrOrNoneCompletedProcess:
        return self.ctx.run(cmd, cwd=project_cwd(self.rust_project_dir), **kwargs)

    def _cargo_toml(self) -> Path:
        return Path(in_project_dir(self.rust_project_dir, CARGO_TOML))

    def _get_cargo(self) -> dict[str, Any]:
        return tomllib.loads(self._cargo_toml().read_text())

    def _workspace_cargo_toml(self) -> Path:
        # cargo's own lookup: the nearest manifest above the member that declares [workspace]
        for directory in self._cargo_toml().resolve().parent.parents:
            manifest = directory / CARGO_TOML
            if manifest.exists() and "workspace" in tomllib.loads(manifest.read_text()):
                return _relative_to_cwd(manifest)
        raise FileNotFoundError(
            f"{self._cargo_toml()} inherits its version, but no workspace Cargo.toml is above it"
        )

    def _inherits_workspace_version(self) -> bool:
        return isinstance(self._get_cargo()["package"]["version"], dict)

    def _version_cargo_toml(self) -> tuple[Path, str | None]:
        if self._inherits_workspace_version():
            return self._workspace_cargo_toml(), "workspace.package"
        return self._cargo_toml(), "package"

    def _get_version_from_cargo_toml(self) -> str:
        if self._inherits_workspace_version():
            workspace = tomllib.loads(self._workspace_cargo_toml().read_text())
            return workspace["workspace"]["package"]["version"]
        return super()._get_version_from_cargo_toml()

    def _get_lint_steps(self) -> LintSteps:
        cwd = project_cwd(self.rust_project_dir)
        formatter = partial(self._command_lint_step, tier="fast", at="format", cwd=cwd)
        return (
            super()
            ._get_lint_steps()
            .replace("cargo-sort", formatter("cargo sort"))
            .replace(
                "cargo-fmt",
                formatter("cargo +nightly fmt -- --check || (cargo +nightly fmt && exit 1)"),
            )
            .replace(
                "clippy",
                self._command_lint_step(
                    "cargo +nightly clippy --all-targets --all-features -- -D warnings",
                    at="check",
                    parallel=True,
                    cwd=cwd,
                ),
            )
        )

    def _get_ci_cache_paths(self) -> set[str]:
        target = in_project_dir(
            Path(find_up(self.rust_project_dir, CARGO_LOCK)).parent.as_posix(), TARGET
        )
        return _swap(super()._get_ci_cache_paths(), TARGET, target)

    def _get_ci_cache_key_files(self) -> set[str]:
        lockfile = find_up(self.rust_project_dir, CARGO_LOCK)
        return _swap(super()._get_ci_cache_key_files(), CARGO_LOCK, lockfile)

    def _setup_rustup(self) -> None:
        run_rustup_update(self.ctx.run, dry_run=self.ctx.dry_run)
        self.ctx.run("rustup install stable")

    def _get_update_steps(self) -> UpdateSteps:
        return (
            super()
            ._get_update_steps()
            .replace(
                "rustup", run=lambda: run_rustup_update(self.ctx.run, dry_run=self.ctx.dry_run)
            )
            .replace("cargo-update", run=lambda: self._rust_run("cargo update"))
        )


def _relative_to_cwd(path: Path) -> Path:
    try:
        return path.relative_to(Path.cwd().resolve())
    except ValueError:
        return path


def _swap(values: set[str], old: str, new: str) -> set[str]:
    return (values - {old}) | {new} if old in values else values


__all__ = ["RustSpace", "run_rustup_update"]
