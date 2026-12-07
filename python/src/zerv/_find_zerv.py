from __future__ import annotations

import os
import sysconfig

from zerv._errors import BinaryNotFoundError

ZERV_BIN_ENV = "ZERV_BIN"


def find_bin(name: str) -> str:
    """Return the binary path for the given name."""
    exe = name + sysconfig.get_config_var("EXE")

    scripts_path = os.path.join(sysconfig.get_path("scripts"), exe)
    if os.path.isfile(scripts_path):
        return scripts_path

    user_scheme = sysconfig.get_preferred_scheme("user")

    user_path = os.path.join(
        sysconfig.get_path("scripts", scheme=user_scheme),
        exe,
    )
    if os.path.isfile(user_path):
        return user_path

    pkg_root = os.path.dirname(os.path.dirname(__file__))
    target_path = os.path.join(pkg_root, "bin", exe)
    if os.path.isfile(target_path):
        return target_path

    paths = os.environ.get("PATH", "").split(os.pathsep)
    if len(paths) >= 2:

        def get_last_three_path_parts(path: str) -> list[str]:
            """Return a list of up to the last three parts of a path."""
            parts = []

            while len(parts) < 3:
                head, tail = os.path.split(path)
                if tail or head != path:
                    parts.append(tail)
                    path = head
                else:
                    parts.append(path)
                    break

            return parts

        maybe_overlay = get_last_three_path_parts(paths[0])
        maybe_normal = get_last_three_path_parts(paths[1])
        if (
            len(maybe_normal) >= 3
            and maybe_normal[-1].startswith("pip-build-env-")
            and maybe_normal[-2] == "normal"
            and len(maybe_overlay) >= 3
            and maybe_overlay[-1].startswith("pip-build-env-")
            and maybe_overlay[-2] == "overlay"
        ):
            candidate = os.path.join(paths[0], exe)
            if os.path.isfile(candidate):
                return candidate

    raise BinaryNotFoundError(
        f"No {exe} binary found (looked in {scripts_path}, {user_path} and {target_path}): "
        f"reinstall zerv-version or set {ZERV_BIN_ENV} to its path",
        scripts_path,
    )


def find_zerv_bin() -> str:
    """Return the zerv binary: ``ZERV_BIN`` if set, otherwise the one installed with this package.

    Raises ``ZervError`` with kind ``"BinaryNotFound"`` (also a ``FileNotFoundError``) if no
    binary is found.
    """
    path = os.environ.get(ZERV_BIN_ENV)
    if path:
        if not os.path.isfile(path):
            raise BinaryNotFoundError(f"{ZERV_BIN_ENV} is set to {path}, which is not a file", path)
        return path
    return find_bin("zerv")
