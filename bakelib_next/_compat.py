"""Compatibility copies: bakelib method bodies that bakelib_next changes but cannot hook.

Each copy names the bakelib version it came from and what it changes. Upstream, the change lands
in the original method and the copy here is deleted.
"""

import json
import re
from pathlib import Path
from typing import Any

import typer
import zerv
from bake import CmdType, StrOrNoneCompletedProcess, console, style
from bakelib.spaces.node.space import LOCKFILES, PACKAGE_JSON
from bakelib.spaces.node.space import BaseNodeSpace as _BaseNodeSpace
from bakelib.spaces.rust.space import RustSpace as _RustSpace


class BaseNodeSpaceCompat(_BaseNodeSpace):
    def _node_path(self, name: str) -> Path:
        raise NotImplementedError

    def _node_run(self, cmd: CmdType, **kwargs: Any) -> StrOrNoneCompletedProcess:
        raise NotImplementedError

    def _lockfile_dirs(self) -> list[Path]:
        raise NotImplementedError

    # copied from bakelib 0.0.96 BaseNodeSpace._scripts; changes: reads the package's folder
    def _scripts(self) -> dict[str, str]:
        package_json = self._node_path(PACKAGE_JSON)
        if not package_json.exists():
            return {}
        return json.loads(package_json.read_text()).get("scripts", {})

    # copied from bakelib 0.0.96 BaseNodeSpace._run_script; changes: runs in the package's folder
    def _run_script(self, name: str) -> None:
        self._node_run(f"{self._package_manager()} run {name}")

    # copied from bakelib 0.0.96 BaseNodeSpace._fail_on_stray_lockfiles; changes: looks in the
    # package's folder and every folder above it up to the bakebook, not only in ./
    def _fail_on_stray_lockfiles(self) -> None:
        package_manager = self._package_manager()
        stray = [
            (directory / name).as_posix()
            for directory in self._lockfile_dirs()
            for name, owner in LOCKFILES.items()
            if owner != package_manager and (directory / name).exists()
        ]
        if not stray:
            return
        for path in stray:
            console.error(
                f"{style.code(path)} is a {LOCKFILES[Path(path).name]} lockfile, but this repo "
                f"uses {package_manager} ({type(self).__name__}): delete it",
                highlight=False,
            )
        raise typer.Exit(1)


class RustSpaceCompat(_RustSpace):
    def _version_cargo_toml(self) -> tuple[Path, str | None]:
        raise NotImplementedError

    # copied from bakelib 0.0.96 RustSpace._set_version_in_cargo_toml; changes: honours dry run,
    # writes the manifest that holds the version (the member's, or the workspace root's when
    # inherited) instead of ./Cargo.toml
    def _set_version_in_cargo_toml(self, version: str) -> None:
        version = zerv.render(version=version, output_format="semver")
        cargo_toml, section = self._version_cargo_toml()
        original_version = self._get_version_from_cargo_toml()
        content = cargo_toml.read_text()
        head, body = _split_at_section(content, section)
        body = re.sub(
            r'(^version\s*=\s*)"[^"]*"',
            rf'\1"{version}"',
            body,
            count=1,
            flags=re.MULTILINE,
        )
        if not self.ctx.dry_run:
            cargo_toml.write_text(head + body)
        console.echo(
            f"{cargo_toml.as_posix()}: update [bold cyan]{self._package_name}[/bold cyan] "
            f"version {original_version} => {version}",
            highlight=False,
        )


def _split_at_section(content: str, section: str | None) -> tuple[str, str]:
    if section is None:
        return "", content
    match = re.search(rf"^\[{re.escape(section)}\]\s*$", content, flags=re.MULTILINE)
    if match is None:
        return "", content
    return content[: match.end()], content[match.end() :]
