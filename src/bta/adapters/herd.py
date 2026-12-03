"""Herd of Top Traders: reads the meter file (a path, or a raw GitHub URL) and calls at +30 or -30."""
from __future__ import annotations

import json
import os
import urllib.request

from .meter import calls_from_score

DEFAULT = "/workspace/herd-of-top-traders/data/meter.json"
URL = "https://raw.githubusercontent.com/PrafullJ0shi/herd-of-top-traders/main/data/meter.json"


def _load(src: str) -> dict:
    if src.startswith("http"):
        with urllib.request.urlopen(src, timeout=20) as r:
            return json.loads(r.read())
    with open(src) as f:
        return json.load(f)


def collect(cfg: dict, name: str, now, coins: list[str], mids: dict) -> tuple[list[dict], list[str]]:
    src = os.environ.get("BTA_HERD_METER", DEFAULT if os.path.exists(DEFAULT) else URL)
    m = _load(src)
    age = now.timestamp() - float(m["built_at_unix"])
    notes = []
    if age > cfg.get("max_source_age_s", 1200):
        return [], [f"{name}: meter file is {age/60:.0f} min old, too stale to call from"]
    out = []
    for coin in coins:
        d = m["coins"].get(coin)
        if not d or d.get("score") is None:
            notes.append(f"{name}: no score for {coin}")
            continue
        got = calls_from_score(name, cfg.get("version", "v1"), coin, float(d["score"]), cfg["threshold"], mids[coin], now,
                               extra={"source": "herd meter", "source_label": d.get("label"), "source_as_of_unix": int(m["built_at_unix"])})
        notes.append(f"{name}: {coin} score {d['score']:+.1f}, " + ("no call" if not got else f"{got[0]['direction']}"))
        out += got
    return out, notes
