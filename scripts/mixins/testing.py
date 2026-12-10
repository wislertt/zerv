from typing import Annotated

import typer
from bake import command
from bakelib import params

from bakelib_next import PythonSpace, RustSpace
from scripts.mixins.npm import NpmMixin

ROOT_TESTS = "tests"


class ZervTestMixin(RustSpace, PythonSpace, NpmMixin):
    zerv_test_native_git: bool = False
    zerv_test_docker: bool = True
    zerv_force_rust_log_off: bool = False

    def _update_config(self, **kwargs: bool | None) -> None:
        for key, value in kwargs.items():
            if value is not None:
                setattr(self, key, value)

    @command()
    def test_rust(
        self,
        *,
        zerv_test_native_git: bool | None = None,
        zerv_test_docker: bool | None = None,
        zerv_force_rust_log_off: bool | None = None,
    ):
        self._update_config(
            zerv_test_native_git=zerv_test_native_git,
            zerv_test_docker=zerv_test_docker,
            zerv_force_rust_log_off=zerv_force_rust_log_off,
        )

        env: dict[str, str] = {}
        env["ZERV_TEST_NATIVE_GIT"] = str(self.zerv_test_native_git).lower()
        env["ZERV_TEST_DOCKER"] = str(self.zerv_test_docker).lower()
        env["ZERV_FORCE_RUST_LOG_OFF"] = str(self.zerv_force_rust_log_off).lower()
        env["RUST_BACKTRACE"] = "1"
        env["RUST_LOG"] = "cargo_tarpaulin=off"

        self.ctx.run(
            "cargo tarpaulin "
            "--features test-utils "
            "--out Xml --out Html --out Lcov "
            "--output-dir coverage "
            "--include-tests "
            "--timeout 600 "
            "--skip-clean "
            "--implicit-test-threads "
            "--exclude-files 'rust/src/main.rs' "
            "--exclude-files '**/tests/**' "
            "--exclude-files 'rust/src/test_utils/git/native.rs' "
            "-- --quiet",
            env=env,
            shell=True,
        )

    @command()
    def test_python(
        self,
        build: Annotated[
            bool, typer.Option("--build", "-b", help="Build before running tests")
        ] = False,
        durations: params.DurationsOption = None,
    ):
        # the package tests' conftest links the freshly built binary into the venv
        if build:
            self._python_run("maturin develop")
        self._test(
            tests_paths="tests", coverage_path="src/zerv", durations=durations, parallel=True
        )
        root_tests = f"uv run pytest {ROOT_TESTS}"
        if durations is not None:
            root_tests += f" --durations={durations}"
        self.ctx.run(root_tests)

    def test(
        self,
        durations: params.DurationsOption = None,
        zerv_test_native_git: bool | None = None,
        zerv_test_docker: bool | None = None,
        zerv_force_rust_log_off: bool | None = None,
    ) -> None:
        self._update_config(
            zerv_test_native_git=zerv_test_native_git,
            zerv_test_docker=zerv_test_docker,
            zerv_force_rust_log_off=zerv_force_rust_log_off,
        )

        self.test_rust()
        self.test_python(build=True, durations=durations)
        self.test_js(build=True)

    @command()
    def open_coverage(self):
        self.ctx.run("open coverage/tarpaulin-report.html")
