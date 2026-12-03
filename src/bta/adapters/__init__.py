"""Adapters turn a forecaster's own output into calls in the common format.

Every adapter has `collect(cfg, name, now, coins) -> list[call]`. A call is a plain dict, see docs/CALL_FORMAT.md.
"""
from __future__ import annotations

from importlib import import_module


def get(name: str):
    return import_module(f"bta.adapters.{name}")
