from pathlib import Path

from bakelib.spaces.base import BaseSpace, LintStep


class _LintSpace(BaseSpace):
    def _command_lint_step(
        self,
        command: str,
        *,
        at: str,
        tier: str = "slow",
        parallel: bool = False,
        cwd: Path | str | None = None,
    ) -> LintStep:
        return LintStep(lambda: self.ctx.run(command, cwd=cwd), at=at, tier=tier, parallel=parallel)
