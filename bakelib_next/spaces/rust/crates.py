from typing import TYPE_CHECKING

from bakelib.spaces.rust.crates import CratesPublisher as _CratesPublisher

from bakelib_next.spaces.lib.publisher import echo_would_remove

if TYPE_CHECKING:
    from bake.cli.common.context import Context

TARGET_PACKAGE = "target/package"


class CratesPublisher(_CratesPublisher):
    @classmethod
    def _pre_publish_setup(cls, ctx: "Context") -> None:
        if not ctx.dry_run:
            super()._pre_publish_setup(ctx)
            return
        echo_would_remove(TARGET_PACKAGE)


__all__ = ["CratesPublisher"]
