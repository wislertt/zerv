"""Compatibility copies: bakelib method bodies that bakelib_next changes but cannot hook.

Each copy names the bakelib version it came from and what it changes. Upstream, the change lands
in the original method and the copy here is deleted.
"""

import re
from pathlib import Path

import zerv
from bake import console
from bakelib.spaces.rust.space import CARGO_TOML
from bakelib.spaces.rust.space import RustSpace as _RustSpace


class RustSpaceCompat(_RustSpace):
    # copied from bakelib 0.0.96 RustSpace._set_version_in_cargo_toml; change: honours dry run
    def _set_version_in_cargo_toml(self, version: str) -> None:
        version = zerv.render(version=version, output_format="semver")
        cargo_toml = Path(CARGO_TOML)
        original_version = self._get_version_from_cargo_toml()
        content = cargo_toml.read_text()
        content = re.sub(
            r'(^version\s*=\s*)"[^"]*"',
            rf'\1"{version}"',
            content,
            count=1,
            flags=re.MULTILINE,
        )
        if not self.ctx.dry_run:
            cargo_toml.write_text(content)
        console.echo(
            f"Cargo.toml: update [bold cyan]{self._package_name}[/bold cyan] "
            f"version {original_version} => {version}",
            highlight=False,
        )
