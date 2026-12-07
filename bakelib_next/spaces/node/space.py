import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any, ClassVar

import zerv
from bake import CmdType, StrOrNoneCompletedProcess, console
from bakelib.spaces.base import UpdateSteps
from bakelib.spaces.node.space import BUN_INSTALL, PACKAGE_JSON
from bakelib.spaces.node.space import BunSpace as _BunSpace

from bakelib_next._compat import BaseNodeSpaceCompat
from bakelib_next.utils import find_up, folder_and_parents, in_project_dir, project_cwd, swap

BUN_LOCK = "bun.lock"
NODE_MODULES = "node_modules"

IGNORE_SCRIPTS = "--ignore-scripts"
_VERSION_FIELD = re.compile(r'^(?P<head>\s*"version"\s*:\s*)"[^"]*"', re.MULTILINE)
_BUN_INSTALL_SEGMENT = re.compile(
    r"(?P<install>(?<![\w./-])bun\s+(?:install|i|add)(?![\w-])[^;&|\n]*?)(?P<end>\s*(?:[;&|\n]|$))"
)


def _skipping_lifecycle_scripts(command: str) -> str:
    # a compromised dependency's lifecycle scripts would run with the CI runner's secrets
    def add_flag(match: re.Match[str]) -> str:
        if IGNORE_SCRIPTS in match["install"].split():
            return match[0]
        return f"{match['install']} {IGNORE_SCRIPTS}{match['end']}"

    return _BUN_INSTALL_SEGMENT.sub(add_flag, command)


class BaseNodeSpace(BaseNodeSpaceCompat):
    # the package's folder, relative to the bakebook; "." keeps the package at the bakebook's root
    node_project_dir: ClassVar[str] = "."

    def _node_run(self, cmd: CmdType, **kwargs: Any) -> StrOrNoneCompletedProcess:
        return self.ctx.run(cmd, cwd=project_cwd(self.node_project_dir), **kwargs)

    def _node_path(self, name: str) -> Path:
        return Path(in_project_dir(self.node_project_dir, name))

    def _lockfile_dirs(self) -> list[Path]:
        # a workspace keeps its lockfile above the package, so a stray one there counts too
        return folder_and_parents(self.node_project_dir)

    def _get_version_from_package_json(self) -> str:
        return json.loads(self._node_path(PACKAGE_JSON).read_text())["version"]

    def _get_version_sources(self) -> dict[str, Callable[[], str]]:
        return {PACKAGE_JSON: self._get_version_from_package_json, **super()._get_version_sources()}

    def _set_version(self, value: str) -> None:
        super()._set_version(value)
        version = zerv.render(version=value, output_format="semver")
        package_json = self._node_path(PACKAGE_JSON)
        original_version = self._get_version_from_package_json()
        # the first "version" key in the file is the package's own: package.json lists it at the top
        content = _VERSION_FIELD.sub(rf'\g<head>"{version}"', package_json.read_text(), count=1)
        if json.loads(content).get("version") != version:
            raise ValueError(f"{package_json} has no top-level version to set")
        if not self.ctx.dry_run:
            package_json.write_text(content)
        console.echo(
            f"{package_json.as_posix()}: update version {original_version} => {version}",
            highlight=False,
        )


class BunSpace(BaseNodeSpace, _BunSpace):
    def _bun_install_args(self) -> list[str]:
        cwd = project_cwd(self.node_project_dir)
        return [*BUN_INSTALL.split(), *(["--cwd", cwd] if cwd else [])]

    def _bun_install(self, *, ci: bool = False) -> str:
        return " ".join([*self._bun_install_args(), *([IGNORE_SCRIPTS] if ci else [])])

    def _get_install_commands(self) -> list[str]:
        return [
            self._bun_install() if command == BUN_INSTALL else command
            for command in super()._get_install_commands()
        ]

    def _get_ci_install_commands(self) -> list[str]:
        # any bun install, even one a subclass spelled out itself, so an override cannot drop it
        return [
            _skipping_lifecycle_scripts(command) for command in super()._get_ci_install_commands()
        ]

    def _get_ci_cache_paths(self) -> set[str]:
        node_modules = self._node_path(NODE_MODULES).as_posix()
        return swap(super()._get_ci_cache_paths(), NODE_MODULES, node_modules)

    def _get_ci_cache_key_files(self) -> set[str]:
        key_files = swap(
            super()._get_ci_cache_key_files(), BUN_LOCK, find_up(self.node_project_dir, BUN_LOCK)
        )
        return swap(key_files, PACKAGE_JSON, self._node_path(PACKAGE_JSON).as_posix())

    def _get_update_steps(self) -> UpdateSteps:
        return (
            super()
            ._get_update_steps()
            .replace("bun-update", run=lambda: self._node_run("bun update"))
        )


__all__ = ["BaseNodeSpace", "BunSpace"]
