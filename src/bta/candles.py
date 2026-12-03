"""Public Hyperliquid candles, cached in data/candles/ so a grade can be reproduced offline."""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from pathlib import Path

from .core import ROOT

API = "https://api.hyperliquid.xyz/info"
CACHE = ROOT / "data" / "candles"
INTERVAL_MS = {"1m": 60_000, "5m": 300_000, "15m": 900_000}
ORDER = ("1m", "5m", "15m")


def _post(body: dict, tries: int = 3):
    data = json.dumps(body).encode()
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(API, data=data, headers={"content-type": "application/json"})
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if 400 <= e.code < 500 and e.code != 429:
                raise RuntimeError(f"Hyperliquid rejected the request: {e}")
            last = e
            time.sleep(1.5 * (i + 1))
        except Exception as e:  # network errors are retried, then raised
            last = e
            time.sleep(1.5 * (i + 1))
    raise RuntimeError(f"Hyperliquid request failed: {last}")


def all_mids() -> dict[str, float]:
    return {k: float(v) for k, v in _post({"type": "allMids"}).items()}


def _path(coin: str, interval: str) -> Path:
    return CACHE / f"{coin}_{interval}.jsonl"


_MEM: dict[tuple, dict] = {}
_TRIED: set[tuple] = set()


def load(coin: str, interval: str) -> dict[int, dict]:
    k = (str(CACHE), coin, interval)
    if k not in _MEM:
        _MEM[k] = _read(coin, interval)
    return _MEM[k]


def _read(coin: str, interval: str) -> dict[int, dict]:
    p = _path(coin, interval)
    out: dict[int, dict] = {}
    if p.exists():
        for line in p.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                out[r["t"]] = r
    return out


def _save_new(coin: str, interval: str, rows: list[dict]) -> int:
    have = load(coin, interval)
    new = [r for r in rows if r["t"] not in have]
    if new:
        for r in new:
            have[r["t"]] = r
        CACHE.mkdir(parents=True, exist_ok=True)
        with _path(coin, interval).open("a") as f:
            for r in sorted(new, key=lambda r: r["t"]):
                f.write(json.dumps(r, separators=(",", ":")) + "\n")
    return len(new)


def fetch(coin: str, interval: str, start_ms: int, end_ms: int) -> int:
    start_ms, end_ms = int(start_ms), int(end_ms)
    """Fetch closed candles in [start_ms, end_ms] and append the unseen ones to the cache."""
    step = INTERVAL_MS[interval]
    n = 0
    cur = start_ms
    while cur < end_ms:
        chunk_end = min(end_ms, cur + 4500 * step)
        rows = _post({"type": "candleSnapshot", "req": {"coin": coin, "interval": interval, "startTime": cur, "endTime": chunk_end}})
        keep = [{"t": r["t"], "o": float(r["o"]), "h": float(r["h"]), "l": float(r["l"]), "c": float(r["c"])} for r in rows]
        n += _save_new(coin, interval, keep)
        cur = chunk_end + 1
    return n


def open_at_or_after(coin: str, interval: str, t_ms: int, offline: bool, max_gap_candles: int = 2) -> tuple[int, float] | None:
    """Return (candle start, open) of the first candle starting at or after t_ms.

    Looks in the cache. Unless offline, fetches from the API when the cache has nothing close enough.
    The candle must start within `max_gap_candles` intervals of t_ms, so a data gap never silently
    stretches a holding period.
    """
    step = INTERVAL_MS[interval]
    def find():
        c = load(coin, interval)
        for k in range(max_gap_candles + 1):          # candle starts sit on the interval grid
            t = -(-t_ms // step) * step + k * step
            if t in c:
                return t, c[t]["o"]
        return None
    hit = find()
    if hit or offline:
        return hit
    now_ms = int(time.time() * 1000)
    if t_ms + step > now_ms:       # the candle has not closed yet
        return None
    key = (coin, interval, t_ms // (200 * step))
    if key in _TRIED:
        return None
    _TRIED.add(key)
    try:
        fetch(coin, interval, t_ms - step, min(now_ms, t_ms + 6 * step))
    except RuntimeError:
        return None
    return find()
