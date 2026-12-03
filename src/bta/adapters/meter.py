"""Shared rule for the meters: a call when the score reaches the forecaster's own threshold."""
from __future__ import annotations

from ..core import HORIZON_S, iso, new_nonce


def calls_from_score(forecaster: str, rule_version: str, coin: str, score: float, threshold: float, ref: float, now, horizons=None, extra=None):
    if abs(score) < threshold:
        return []
    direction = "long" if score > 0 else "short"
    out = []
    for hz in horizons or HORIZON_S:
        call = {"forecaster": forecaster, "coin": coin, "direction": direction, "horizon": hz, "entry_ref": ref,
                "created_utc": iso(now), "rule_version": rule_version, "strength": round(abs(score), 1), "nonce": new_nonce()}
        if extra:
            call.update(extra)
        out.append(call)
    return out
