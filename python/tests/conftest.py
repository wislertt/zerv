from __future__ import annotations

import pytest

from tests.utils import symlink_zerv_to_venv_bin


def pytest_configure(config: pytest.Config) -> None:
    # Windows locks a running zerv.exe, so only the xdist controller may replace it
    if not hasattr(config, "workerinput"):
        symlink_zerv_to_venv_bin()
