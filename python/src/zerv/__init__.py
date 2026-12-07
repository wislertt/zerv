from __future__ import annotations

from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as _version
from typing import Literal

from zerv._errors import BinaryNotFoundError, ZervError
from zerv._find_zerv import find_zerv_bin
from zerv._generated import *  # noqa: F403
from zerv._generated import check, flow, render, version


def _get_version() -> str:
    try:
        return _version("zerv-version")
    except PackageNotFoundError:
        return "0.0.0"


__version__ = _get_version()
__all__ = [
    "BinaryNotFoundError",
    "ZervError",
    "check",
    "find_zerv_bin",
    "flow",
    "render",
    "version",
]

# Not used by any generated signature; kept so existing imports keep working.
CalverSchema = Literal[
    "calver",
    "calver-no-context",
    "calver-base",
    "calver-base-prerelease",
    "calver-base-prerelease-post",
    "calver-base-prerelease-post-dev",
    "calver-base-context",
    "calver-base-prerelease-context",
    "calver-base-prerelease-post-context",
    "calver-base-prerelease-post-dev-context",
    "calver-context",
]

BumpType = Literal[
    "epoch",
    "major",
    "minor",
    "patch",
    "pre_release_label",
    "pre_release_num",
    "post",
    "dev",
]
