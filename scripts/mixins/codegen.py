from typing import Annotated

import typer
from bake import Bakebook, command, console

from scripts.codegen import generate


class CodegenMixin(Bakebook):
    @command(help="Regenerate wrapper option types from `zerv describe-args`")
    def codegen(
        self,
        check: Annotated[
            bool, typer.Option("--check", help="Fail if the committed files are stale")
        ] = False,
    ):
        describe = self.ctx.run(
            "cargo run --quiet -- describe-args", capture_output=True, stream=False
        )
        outputs = generate(describe.stdout)
        for path, content in outputs.items():
            path.write_text(content, encoding="utf-8", newline="\n")

        paths = " ".join(str(path) for path in outputs)
        python_paths = " ".join(str(path) for path in outputs if path.suffix == ".py")
        ts_paths = " ".join(str(path) for path in outputs if path.suffix == ".ts")
        self.ctx.run(f"uv run ruff check --fix --quiet {python_paths}")
        self.ctx.run(f"uv run ruff format --quiet {python_paths}")
        self.ctx.run(f"oxfmt {ts_paths}")
        if not check:
            return

        status = self.ctx.run(f"git status --porcelain -- {paths}", capture_output=True)
        # second porcelain column is the worktree state: staged-but-uncommitted output is fresh
        if any(line[1] != " " for line in status.stdout.splitlines()):
            self.ctx.run(f"git --no-pager diff -- {paths}")
            console.error("Generated wrapper files are stale: run `bake codegen` and commit")
            raise typer.Exit(1)

    @command()
    def extract_mermaid_svgs(self):
        self.ctx.run("./scripts/extract_mermaid_from_markers.sh")
