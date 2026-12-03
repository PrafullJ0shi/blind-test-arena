"""The fixed scoring script, version v1. Everything here is written down in PREREGISTRATION.md."""
from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime

from . import SCORING_VERSION, candles
from .core import (COMMITS, GIT_WINDOW_S, HORIZON_S, LOCK_WINDOW_S, REVEAL_GRACE_S, REVEALS, ROOT, iso, ms,
                   now_utc, parse, read_jsonl)
from .stats import binom_two_sided, calibration, signflip_p, wilson

FEE_BPS_SIDE = 4.5
SLIP_BPS_SIDE = 2.0
COST = 2 * (FEE_BPS_SIDE + SLIP_BPS_SIDE) / 10_000   # 13 bps round trip
RISK_UNIT = {"1h": 0.005, "4h": 0.010, "24h": 0.025}
MIN_N_INDEP = 30
REF_MISMATCH_BPS = 100


def grade_call(call: dict, offline: bool = False, now: datetime | None = None) -> dict:
    """Grade one revealed call. Returns a dict with status 'graded' or 'pending'."""
    coin, hz = call["coin"], call["horizon"]
    created = ms(call["created_utc"])
    if now is not None and created + HORIZON_S[hz] * 1000 > now.timestamp() * 1000:
        return {"status": "open", "why": "horizon not reached yet"}
    for iv in candles.ORDER:
        e = candles.open_at_or_after(coin, iv, created, offline)
        if not e:
            continue
        x = candles.open_at_or_after(coin, iv, e[0] + HORIZON_S[hz] * 1000, offline)
        if not x:
            continue
        sign = 1 if call["direction"] == "long" else -1
        gross = sign * (x[1] / e[1] - 1)
        net = gross - COST
        gap = abs(e[1] / call["entry_ref"] - 1) * 10_000
        return {"status": "graded", "interval": iv, "entry_t": e[0], "entry_px": e[1], "exit_t": x[0], "exit_px": x[1],
                "gross": gross, "net": net, "R": net / RISK_UNIT[hz], "win": net > 0,
                "ref_gap_bps": round(gap, 1), "ref_mismatch": gap > REF_MISMATCH_BPS}
    return {"status": "pending", "why": "candles not available yet"}


def forfeit(c: dict) -> dict:
    return {"status": "forfeit", "net": None, "R": -1.0, "win": False, "gross": None}


def build_rows(offline: bool = False, now: datetime | None = None, git_times: dict | None = None) -> list[dict]:
    """One row per committed call: its status, its grade and the checks that decide blind or not."""
    now = now or now_utc()
    commits = read_jsonl(COMMITS)
    reveals = {r["hash"]: r for r in read_jsonl(REVEALS)}
    rows = []
    for c in commits:
        base = {"hash": c["hash"], "forecaster": c["forecaster"], "horizon": c["horizon"], "mode": c["mode"],
                "committed_utc": c["committed_utc"]}
        rv = reveals.get(c["hash"])
        if not rv:
            # Committed horizon is unknown until reveal, so the deadline uses the commit time plus the horizon.
            deadline = parse(c["committed_utc"]).timestamp() + HORIZON_S[c["horizon"]] + REVEAL_GRACE_S
            if now.timestamp() > deadline:
                rows.append({**base, **forfeit(c), "scope": c["mode"], "coin": None, "direction": None, "valid_blind": c["mode"] == "blind"})
            else:
                rows.append({**base, "status": "locked", "scope": c["mode"], "coin": None, "direction": None, "valid_blind": c["mode"] == "blind"})
            continue
        call = rv["call"]
        base.update(coin=call["coin"], direction=call["direction"], created_utc=call["created_utc"],
                    entry_ref=call["entry_ref"], strength=call.get("strength"), confidence=call.get("confidence"))
        lag = parse(c["committed_utc"]).timestamp() - parse(call["created_utc"]).timestamp()
        valid = c["mode"] == "blind" and 0 <= lag <= LOCK_WINDOW_S
        if valid and git_times is not None:
            g = git_times.get(c["hash"])
            valid = g is not None and g - parse(call["created_utc"]).timestamp() <= GIT_WINDOW_S
        scope = "blind" if valid else ("historical" if c["mode"] == "historical" else "late")
        g = grade_call(call, offline, now)
        rows.append({**base, **g, "scope": scope, "valid_blind": valid})
    return rows


def independent(rows: list[dict]) -> list[dict]:
    """Greedy, per coin: keep a call only if it starts at least one horizon after the last kept one."""
    keep, last = [], {}
    for r in sorted(rows, key=lambda r: r["created_utc"]):
        t = parse(r["created_utc"]).timestamp()
        k = r["coin"]
        if k in last and t < last[k] + HORIZON_S[r["horizon"]]:
            continue
        last[k] = t
        keep.append(r)
    return keep


def verdict(n_indep: int, p_bin: float, p_perm: float, hit: float, mean_net: float, alpha: float) -> str:
    if n_indep < MIN_N_INDEP:
        return f"not distinguishable from chance: only {n_indep} independent calls so far ({MIN_N_INDEP} needed)"
    if p_bin < alpha and p_perm < alpha and hit > 0.5 and mean_net > 0:
        return "distinguishable from chance, positive after costs (first block, not yet repeated)"
    if p_bin < alpha and p_perm < alpha and hit < 0.5:
        return "distinguishable from chance, worse than a random direction"
    return "not distinguishable from chance"


def cell_stats(rs: list[dict], alpha: float) -> dict:
    graded = [r for r in rs if r["status"] in ("graded", "forfeit")]
    ind = independent([r for r in graded if r["status"] == "graded"])
    wins = sum(1 for r in graded if r["win"])
    iw = sum(1 for r in ind if r["win"])
    lo, hi = wilson(wins, len(graded))
    nets = [r["net"] for r in graded if r["net"] is not None]
    forf = [r for r in graded if r["status"] == "forfeit"]
    mean_R = (sum(r["R"] for r in graded) / len(graded)) if graded else None
    if ind:
        mean_net_ind = sum(r["net"] for r in ind) / len(ind)
        p_bin = binom_two_sided(iw, len(ind))
        p_perm = signflip_p([r["gross"] for r in ind], COST, mean_net_ind)
        ihit = iw / len(ind)
    else:
        mean_net_ind, p_bin, p_perm, ihit = 0.0, 1.0, 1.0, 0.0
    return {
        "n": len(graded), "wins": wins, "losses": len(graded) - wins, "forfeit": len(forf),
        "hit_rate": wins / len(graded) if graded else None, "hit_ci95": [lo, hi],
        "mean_net_pct": 100 * sum(nets) / len(nets) if nets else None, "mean_R": mean_R,
        "n_indep": len(ind), "hit_rate_indep": ihit if ind else None, "p_binomial": p_bin if ind else None,
        "p_permutation": p_perm if ind else None, "alpha": alpha,
        "verdict": verdict(len(ind), p_bin, p_perm, ihit, mean_net_ind, alpha),
    }


def leaderboard(offline: bool = False, now: datetime | None = None, git_times: dict | None = None) -> dict:
    rows = build_rows(offline, now, git_times)
    cells: dict[tuple, list] = defaultdict(list)
    for r in rows:
        if r["scope"] in ("blind", "historical", "late"):
            cells[(r["scope"], r["forecaster"], r["horizon"])].append(r)
    # multiple testing correction counts only blind cells that are big enough to be tested
    m = 0
    for (scope, f, h), rs in cells.items():
        if scope == "blind" and len(independent([r for r in rs if r["status"] == "graded"])) >= MIN_N_INDEP:
            m += 1
    alpha = 0.05 / max(1, m)
    table = []
    for (scope, f, h), rs in sorted(cells.items()):
        s = cell_stats(rs, alpha)
        s.update(scope=scope, forecaster=f, horizon=h,
                 locked=sum(1 for r in rs if r["status"] == "locked"), open=sum(1 for r in rs if r["status"] == "open"), pending=sum(1 for r in rs if r["status"] == "pending"))
        table.append(s)
    cal = {}
    for scope in ("blind", "historical"):
        by = defaultdict(list)
        for r in rows:
            if r["scope"] == scope and r["status"] == "graded" and r.get("confidence"):
                by[r["forecaster"]].append((r["confidence"], r["gross"] > 0))
        for f, pairs in by.items():
            cal[f"{scope}:{f}"] = calibration(pairs) | {"shown": len(pairs) >= 30}
    return {
        "scoring_version": SCORING_VERSION, "costs_bps_round_trip": COST * 10_000, "risk_unit": RISK_UNIT,
        "alpha_blind": alpha, "m_blind_cells_tested": m, "table": table, "calibration": cal,
        "counts": {s: sum(1 for r in rows if r["scope"] == s) for s in ("blind", "historical", "late")},
        "status_counts": {s: sum(1 for r in rows if r["status"] == s) for s in ("graded", "open", "pending", "locked", "forfeit")},
        "calls": [{k: r.get(k) for k in ("hash", "scope", "forecaster", "coin", "direction", "horizon", "created_utc", "status",
                                         "entry_px", "exit_px", "interval", "gross", "net", "R", "win", "ref_mismatch", "confidence")}
                  for r in rows],
    }
