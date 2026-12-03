"""Import Herd's older logged signals as historical calls. They are not blind and never count in a verdict."""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone

from .core import HORIZON_S, iso, new_nonce

HERD_DIR = os.environ.get("BTA_HERD_DIR", "/workspace/herd-of-top-traders/data")
KINDS = ("live_call", "persistent_lean", "entry_copy", "fresh_entry")


def herd_calls() -> list[dict]:
    log = json.load(open(f"{HERD_DIR}/signal_log.json"))
    plan = {c["id"]: c for c in json.load(open(f"{HERD_DIR}/calls.json"))["calls"]}
    out = []
    for r in sorted(log["rows"], key=lambda r: r["t_ms"]):
        if r["type"] not in KINDS or r.get("side") not in ("LONG", "SHORT"):
            continue
        created = iso(datetime.fromtimestamp(r["t_ms"] / 1000, tz=timezone.utc))
        cid = r["id"].split("live_call-", 1)[-1] if r["type"] == "live_call" else None
        conf = None
        if cid in plan:   # Herd's stated chance that the whole trade plan won, not that the direction was right
            conf = round(max(0.5, min(1.0, plan[cid]["probability_win"])), 3)
        for hz in HORIZON_S:
            call = {"forecaster": f"herd:{r['type']}", "coin": r["coin"], "direction": r["side"].lower(), "horizon": hz,
                    "entry_ref": r["mark"], "created_utc": created, "rule_version": "historical",
                    "source_id": r["id"], "nonce": new_nonce(), "note": "historical, imported after the outcome existed"}
            if conf is not None:
                call["confidence"] = conf
                call["confidence_basis"] = "Herd's stated chance that the full trade plan wins, not the chance the direction is right at the horizon"
            out.append(call)
    return out
