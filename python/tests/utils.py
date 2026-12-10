from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

# `repo_path` (-C) looks for .git in that folder only, and the tests run from python/
REPO_ROOT = Path(__file__).resolve().parent.parent.parent


def find_zerv_bin_from_target() -> Path:
    """Find the newest zerv binary in target/release or target/debug."""

    binary_name = "zerv.exe" if sys.platform == "win32" else "zerv"

    candidates = [
        path
        for path in (
            REPO_ROOT / "target" / "release" / binary_name,
            REPO_ROOT / "target" / "debug" / binary_name,
        )
        if path.is_file()
    ]
    if candidates:
        # maturin develop builds debug, so a leftover release build must not shadow it
        return max(candidates, key=lambda path: path.stat().st_mtime)

    raise FileNotFoundError(
        f"Could not find zerv binary (searched for '{binary_name}'). Searched in: "
        f"{REPO_ROOT / 'target' / 'release'}, {REPO_ROOT / 'target' / 'debug'}"
    )


def symlink_zerv_to_venv_bin(zerv_bin: Path | None = None) -> Path:
    """
    Symlink zerv binary to venv bin directory.

    With `bindings = "bin"`, maturin doesn't install the binary to .venv/bin/.
    This creates a symlink from the actual binary location (target/release or target/debug)
    to the venv's bin directory.

    Args:
        zerv_bin: Path to zerv binary. If None, will auto-detect.

    Returns:
        Path to the created symlink/copied binary.
    """
    if zerv_bin is None:
        zerv_bin = find_zerv_bin_from_target()

    if sys.platform == "win32":
        venv_bin = Path(sys.prefix) / "Scripts"
    else:
        venv_bin = Path(sys.prefix) / "bin"

    symlink_name = "zerv.exe" if sys.platform == "win32" else "zerv"
    symlink_path = venv_bin / symlink_name

    # each xdist worker runs this, so build aside and swap in atomically
    staging_path = symlink_path.with_name(f".{symlink_name}.{os.getpid()}")
    try:
        staging_path.symlink_to(zerv_bin)
    except OSError:
        shutil.copy2(zerv_bin, staging_path)
    os.replace(staging_path, symlink_path)

    return symlink_path


def git_repo_without_tags(path: Path) -> str:
    """Initialise a git repo at `path` with one commit and no tags."""
    for args in (
        ["init", "-q"],
        [
            "-c",
            "user.name=t",
            "-c",
            "user.email=t@t",
            "commit",
            "-q",
            "--allow-empty",
            "-m",
            "init",
        ],
    ):
        subprocess.run(["git", *args], cwd=path, check=True)
    return str(path)
