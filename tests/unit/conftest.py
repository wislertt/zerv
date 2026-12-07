from pathlib import Path

import pytest

from tests.unit.bakelib_next.conftest import runs

__all__ = ["fake_home", "runs"]


@pytest.fixture(autouse=True)
def fake_home(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> Path:
    # Spaces clean ~/.rustup and lock under ~/.cache: never let a test reach the real home
    home = tmp_path_factory.mktemp("home")
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.delenv("XDG_CACHE_HOME", raising=False)
    return home
