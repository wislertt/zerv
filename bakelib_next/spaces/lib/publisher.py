from pathlib import Path

from bake import console


def echo_would_remove(path: Path | str) -> None:
    if Path(path).exists():
        console.echo(f"Would remove {Path(path).as_posix()}", highlight=False)


__all__ = ["echo_would_remove"]
