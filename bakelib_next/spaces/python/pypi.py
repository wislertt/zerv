from typing import TYPE_CHECKING

from bakelib.spaces.python.pypi import PyPIPublisher as _PyPIPublisher

from bakelib_next.spaces.lib.publisher import echo_would_remove

if TYPE_CHECKING:
    from bake.cli.common.context import Context

DIST = "dist"


class PyPIPublisher(_PyPIPublisher):
    @classmethod
    def _pre_publish_setup(cls, ctx: "Context") -> None:
        if not ctx.dry_run:
            super()._pre_publish_setup(ctx)
            return
        echo_would_remove(DIST)


__all__ = ["PyPIPublisher"]
