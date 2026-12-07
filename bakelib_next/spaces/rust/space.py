from collections.abc import Callable
from pathlib import Path

from bake import StrOrNoneCompletedProcess, console
from bakelib.spaces.base import UpdateSteps
from bakelib.spaces.rust.space import _cleanup_rustup_temp_dirs as _bakelib_cleanup_rustup_temp_dirs
from bakelib.spaces.rust.space import run_rustup_update as _bakelib_run_rustup_update

from bakelib_next._compat import RustSpaceCompat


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


class RustSpace(RustSpaceCompat):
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
        )


__all__ = ["RustSpace", "run_rustup_update"]
