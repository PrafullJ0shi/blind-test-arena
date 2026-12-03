"""Plugin for forecasters that write their own call files (Crowd Crack, Copy-Lag Lab).

Drop one JSON file per call, or a JSON list of calls, into `inbox/<forecaster>/`. Fields are listed in
docs/CALL_FORMAT.md. `created_utc`, `nonce` and `rule_version` may be left out and are filled in here.
A file is moved to `inbox/<forecaster>/done/` after it has been locked, and files whose `created_utc`
is older than 5 minutes are refused, because the lock has to happen at call time.
"""
from __future__ import annotations

import json
import shutil

from ..core import ROOT, iso, new_nonce, parse, validate_call


def collect(cfg: dict, name: str, now, coins: list[str], mids: dict) -> tuple[list[dict], list[str]]:
    inbox = ROOT / cfg["inbox"]
    out, notes = [], []
    if not inbox.exists():
        return [], [f"{name}: no inbox yet, no calls"]
    for f in sorted(inbox.glob("*.json")):
        items = json.loads(f.read_text())
        items = items if isinstance(items, list) else [items]
        ok = True
        for it in items:
            it = dict(it)
            it.setdefault("forecaster", name)
            it.setdefault("created_utc", iso(now))
            it.setdefault("nonce", new_nonce())
            it.setdefault("rule_version", "v1")
            if it["coin"] in mids:
                it.setdefault("entry_ref", mids[it["coin"]])
            problems = validate_call(it)
            if problems or it["forecaster"] != name:
                notes.append(f"{name}: {f.name} refused: {problems or 'forecaster name differs'}")
                ok = False
                continue
            if now.timestamp() - parse(it["created_utc"]).timestamp() > 300:
                notes.append(f"{name}: {f.name} refused: created_utc is older than 5 minutes")
                ok = False
                continue
            out.append(it)
        done = inbox / "done"
        done.mkdir(exist_ok=True)
        shutil.move(str(f), str(done / f.name))
    return out, notes
