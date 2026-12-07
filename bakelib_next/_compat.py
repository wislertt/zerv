"""Compatibility copies: bakelib method bodies that bakelib_next changes but cannot hook.

Each copy names the bakelib version it came from and what it changes. Upstream, the change lands
in the original method and the copy here is deleted.
"""

import re
from pathlib import Path

import zerv
from bake import console
from bakelib.spaces.rust.space import RustSpace as _RustSpace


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
