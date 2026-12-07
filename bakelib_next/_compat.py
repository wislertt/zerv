"""Compatibility copies: bakelib method bodies that bakelib_next changes but cannot hook.

Each copy names the bakelib version it came from and what it changes. Upstream, the change lands
in the original method and the copy here is deleted.
"""

import importlib.util
import json
import re
from pathlib import Path
from typing import Any

import typer
import zerv
from bake import CmdType, StrOrNoneCompletedProcess, console, style
from bake._params import VerboseBoolOption
from bake.ui.logger import strip_ansi
from bakelib._params import DurationsOption
from bakelib.spaces.node.space import LOCKFILES, PACKAGE_JSON
from bakelib.spaces.node.space import BaseNodeSpace as _BaseNodeSpace
from bakelib.spaces.python.space import PythonSpace as _PythonSpace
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


class PythonSpaceCompat(_PythonSpace):
    def _python_run(self, cmd: str, **kwargs: Any) -> StrOrNoneCompletedProcess:
        raise NotImplementedError

    def _python_tests_path(self, name: str) -> Path:
        raise NotImplementedError

    def _uv_version_command(self, value: str) -> str:
        raise NotImplementedError

    # copied from bakelib 0.0.96 PythonSpace._test; changes: runs pytest in the project dir
    def _test(
        self,
        *,
        tests_paths: str | list[str],
        verbose: bool = False,
        coverage_report: bool = True,
        coverage_path: str = "src",
        markers: str | None = None,
        extra_args: str = "",
        parallel: bool = False,
        durations: int | None = None,
    ) -> None:
        paths = tests_paths if isinstance(tests_paths, str) else " ".join(tests_paths)

        cmd = f"uv run pytest {paths}"

        if coverage_report:
            cmd += (
                f" --cov={coverage_path} --cov-report=html"
                " --cov-report=term-missing --cov-report=xml"
            )

        if parallel and importlib.util.find_spec("xdist") is not None:
            cmd += " -n auto"

        if verbose:
            cmd += " -s -v"

        if markers:
            cmd += f' -m "{markers}"'

        if durations is not None:
            cmd += f" --durations={durations}"

        if extra_args:
            cmd += f" {extra_args}"

        self._python_run(cmd)

    # copied from bakelib 0.0.96 PythonSpace.test_integration, test and test_all; changes: look
    # for the tests folders in the project dir
    def test_integration(
        self,
        verbose: VerboseBoolOption = False,
    ) -> None:
        integration_tests_path = "tests/integration/"
        if self._python_tests_path(integration_tests_path).exists():
            self._test(tests_paths=integration_tests_path, verbose=verbose)
        else:
            self._command_not_available("test_integration")

    def test(self, durations: DurationsOption = None) -> None:
        unit_tests_path = "tests/unit/"
        tests_path = (
            unit_tests_path if self._python_tests_path(unit_tests_path).exists() else "tests/"
        )
        self._test(tests_paths=tests_path, durations=durations)

    def test_all(self) -> None:
        if self._python_tests_path("tests/unit/").exists():
            self._test(tests_paths="tests/")
        else:
            self._command_not_available("test_all")

    # copied from bakelib 0.0.96 PythonSpace._uv_version; changes: reads the project dir's
    # pyproject.toml
    def _uv_version(self) -> tuple[str, str]:
        result = self._python_run(
            "uv version",
            stream=False,
            dry_run=False,
            echo=False,
            capture_output=True,
            clean_capture_output=False,
        )
        package_name, version = strip_ansi((result.stdout or "").strip()).split()
        return package_name, version

    # copied from bakelib 0.0.96 PythonSpace._set_version; changes: sets the project dir's
    # version without syncing a workspace member alone
    def _set_version(self, value: str) -> None:
        super(_PythonSpace, self)._set_version(value)
        self._python_run(
            self._uv_version_command(zerv.render(version=value, output_format="pep440"))
        )


def _split_at_section(content: str, section: str | None) -> tuple[str, str]:
    if section is None:
        return "", content
    match = re.search(rf"^\[{re.escape(section)}\]\s*$", content, flags=re.MULTILINE)
    if match is None:
        return "", content
    return content[: match.end()], content[match.end() :]
