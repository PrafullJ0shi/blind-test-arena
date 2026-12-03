import importlib
import sys

import pytest


@pytest.fixture()
def arena(tmp_path, monkeypatch):
    """A fresh empty repo root for each test."""
    monkeypatch.setenv("BTA_ROOT", str(tmp_path))
    for m in [m for m in sys.modules if m.startswith("bta")]:
        del sys.modules[m]
    import bta.core as core
    import bta.candles as candles
    importlib.reload(core)
    return tmp_path
