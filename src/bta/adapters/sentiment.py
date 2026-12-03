"""Sentiment meter: reads data/meter_latest.json (a path, or a raw GitHub URL) and calls at its threshold."""
from __future__ import annotations

import json
import os
import urllib.request
from datetime import datetime, timezone

from .meter import calls_from_score

DEFAULT = "/workspace/perps-sentiment-meter/data/meter_latest.json"
URL = "https://raw.githubusercontent.com/PrafullJ0shi/perps-sentiment-meter/main/data/meter_latest.json"


def _load(src: str) -> dict:
    if src.startswith("http"):
        with urllib.request.urlopen(src, timeout=20) as r:
            return json.loads(r.read())
    with open(src) as f:
        return json.load(f)


def collect(cfg: dict, name: str, now, coins: list[str], mids: dict) -> tuple[list[dict], list[str]]:
    src = os.environ.get("BTA_SENTIMENT_METER", DEFAULT if os.path.exists(DEFAULT) else URL)
    m = _load(src)
    as_of = datetime.strptime(m["as_of_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    age = now.timestamp() - as_of.timestamp()
    if age > cfg.get("max_source_age_s", 5400):
        return [], [f"{name}: meter file is {age/60:.0f} min old, too stale to call from"]
    out, notes = [], []
    for coin in coins:
        d = m["coins"].get(coin)
        if not d or d.get("meter") is None:
            notes.append(f"{name}: no score for {coin}")
            continue
        got = calls_from_score(name, cfg.get("version", "v1"), coin, float(d["meter"]), cfg["threshold"], mids[coin], now,
                               extra={"source": "sentiment meter", "source_label": d.get("label"), "source_as_of_utc": m["as_of_utc"]})
        notes.append(f"{name}: {coin} meter {d['meter']:+.1f}, " + ("no call" if not got else f"{got[0]['direction']}"))
        out += got
    return out, notes
