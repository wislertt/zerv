import secrets
import shutil
import socket
import tempfile
import time
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING

import typer
from bake import console

if TYPE_CHECKING:
    from bake.cli.common.context import Context

VERDACCIO_IMAGE = (
    "verdaccio/verdaccio:6@sha256:12aa308710fae79576f9901bdcf5caf06dcb2abee52f6d6a25c2ee98fff32614"
)
VERDACCIO_PORT = 4873
READY_ATTEMPTS = 60
# no uplinks: every package comes from this run, never a proxy of npmjs.com
CONFIG = """\
storage: /verdaccio/storage/data
auth:
  htpasswd:
    file: /verdaccio/storage/htpasswd
    max_users: -1
packages:
  "@*/*":
    access: $all
    publish: $anonymous
  "**":
    access: $all
    publish: $anonymous
max_body_size: 200mb
log: {type: stdout, format: pretty, level: warn}
"""


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class Verdaccio:
    """A throwaway Verdaccio in a container, the Test registry of a Rehearsal."""

    def __init__(self, ctx: "Context") -> None:
        self.ctx = ctx
        self.name = f"bake-verdaccio-{secrets.token_hex(4)}"
        self.port = _free_port()
        self._work: Path | None = None

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}/"

    @property
    def npm_args(self) -> list[str]:
        args = ["--registry", self.url]
        if self._work is not None:
            args += ["--userconfig", (self._work / "npmrc").as_posix()]
        return args

    def start(self) -> None:
        self._work = Path(tempfile.mkdtemp(prefix="bake-verdaccio-"))
        config = self._work / "config.yaml"
        config.write_text(CONFIG)
        # Verdaccio asks for auth even under `publish: $anonymous`; any token satisfies it
        token = f"//127.0.0.1:{self.port}/:_authToken=rehearsal\n"
        (self._work / "npmrc").write_text(f"registry={self.url}\n{token}")
        self.ctx.run(
            [
                "docker",
                "run",
                "--detach",
                "--rm",
                "--name",
                self.name,
                "--publish",
                f"127.0.0.1:{self.port}:{VERDACCIO_PORT}",
                "--volume",
                f"{config.as_posix()}:/verdaccio/conf/config.yaml:ro",
                VERDACCIO_IMAGE,
            ]
        )
        self._wait_ready()

    def _wait_ready(self) -> None:
        if self.ctx.dry_run:
            return
        for _ in range(READY_ATTEMPTS):
            ping = self.ctx.run(
                ["npm", "ping", *self.npm_args], check=False, capture_output=True, stream=False
            )
            if ping.returncode == 0:
                console.echo(f"Verdaccio is up at {self.url}", highlight=False)
                return
            time.sleep(1)
        console.error(f"Verdaccio did not answer at {self.url} in {READY_ATTEMPTS}s.", markup=False)
        raise typer.Exit(1)

    def remove(self) -> None:
        self.ctx.run(["docker", "rm", "--force", self.name], check=False, capture_output=True)
        if self._work is not None:
            shutil.rmtree(self._work, ignore_errors=True)

    @contextmanager
    def removed_at_exit(self) -> Generator[None]:
        try:
            yield
        finally:
            self.remove()


__all__ = ["VERDACCIO_IMAGE", "Verdaccio"]
