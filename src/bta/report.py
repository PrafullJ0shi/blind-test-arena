"""Write reports/leaderboard.json, reports/LEADERBOARD.md and reports/calls.md from the ledger."""
from __future__ import annotations

import json

from .core import ROOT

REPORTS = ROOT / "reports"


def pct(x, d=1):
    return "-" if x is None else f"{100 * x:.{d}f}%"


def num(x, d=3):
    return "-" if x is None else f"{x:.{d}f}"


def table(rows: list[dict]) -> list[str]:
    out = ["| Forecaster | Horizon | n | n indep | Wins | Losses | Forfeit | Hit rate (95% CI) | Mean net | Mean R | p binom | p perm | Verdict |",
           "| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | --- |"]
    for r in rows:
        ci = f"{pct(r['hit_rate'], 0)} ({pct(r['hit_ci95'][0], 0)} to {pct(r['hit_ci95'][1], 0)})" if r["n"] else "-"
        net = "-" if r["mean_net_pct"] is None else f"{r['mean_net_pct']:+.2f}%"
        mr = "-" if r["mean_R"] is None else f"{r['mean_R']:+.2f}"
        out.append(f"| {r['forecaster']} | {r['horizon']} | {r['n']} | {r['n_indep']} | {r['wins']} | {r['losses']} | {r['forfeit']} | {ci} | {net} | {mr} | "
                   f"{num(r['p_binomial'])} | {num(r['p_permutation'])} | {r['verdict']} |")
    return out


def write(lb: dict) -> None:
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "leaderboard.json").write_text(json.dumps(lb, indent=1, sort_keys=True) + "\n")
    blind = [r for r in lb["table"] if r["scope"] == "blind"]
    hist = [r for r in lb["table"] if r["scope"] == "historical"]
    late = [r for r in lb["table"] if r["scope"] == "late"]
    sc = lb["status_counts"]
    md = ["# Leaderboard", "",
          f"Scoring `{lb['scoring_version']}`. Costs {lb['costs_bps_round_trip']:.0f} bps round trip. Written by `bta score`; do not edit by hand.", "",
          f"Calls on the ledger: {sum(lb['counts'].values())}. Graded {sc['graded']}, horizon not reached yet {sc['open'] + sc['locked']}, waiting for candle data {sc['pending']}, forfeit {sc['forfeit']}.", "",
          "## Blind calls", "",
          "Locked before the outcome existed. This is the table that counts.", ""]
    graded_blind = [r for r in blind if r["n"] > 0]
    waiting = [r for r in blind if (r.get("locked") or 0) + (r.get("open") or 0) + (r.get("pending") or 0)]
    if graded_blind:
        md += table(graded_blind)
    else:
        md += ["No blind call has reached its horizon yet. Locked calls are listed in `calls.md`."]
    if waiting and not graded_blind:
        bits = []
        for r in waiting:
            w = (r.get("locked") or 0) + (r.get("open") or 0)
            if w:
                bits.append(f"{r['forecaster']} {r['horizon']} ({w} locked)")
        if bits:
            md += ["", "Locked and still inside their horizon: " + "; ".join(bits) + ". Coin and direction stay hidden until reveal."]
    md += ["", f"Multiple testing: {lb['m_blind_cells_tested']} blind cell(s) have 30 independent calls, so the p threshold is {lb['alpha_blind']:.4f}.", ""]
    if late:
        md += ["## Late calls", "", "Committed after the lock window. Shown for completeness, not counted as blind.", ""] + table(late) + [""]
    md += ["## Historical calls (not blind)", "",
           "Herd's older logged signals, imported after their outcomes existed. They show how the grading behaves on real signals. They do not count toward any verdict.", ""]
    md += table(hist) if hist else ["None."]
    md += ["", "## Calibration", ""]
    shown = {k: v for k, v in lb["calibration"].items()}
    if not shown:
        md.append("No call carries a stated confidence yet.")
    for k, v in shown.items():
        flag = "" if v["shown"] else " (fewer than 30 calls, not interpreted)"
        md += [f"**{k}**, n {v['n']}, Brier {num(v['brier'])} against 0.25 for a coin flip{flag}", "",
               "| Stated | n | Observed |", "| --- | ---: | ---: |"]
        md += [f"| {b['bin']} (mean {b['stated']:.2f}) | {b['n']} | {b['observed']:.2f} |" for b in v["bins"]] + [""]
    (REPORTS / "LEADERBOARD.md").write_text("\n".join(md) + "\n")
    cl = ["# Every call", "", "One line per call on the ledger, losses included. Nothing is removed.", "",
          "| Scope | Forecaster | Coin | Dir | Horizon | Created (UTC) | Status | Entry | Exit | Net | R |", "| --- | --- | --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: |"]
    for c in sorted(lb["calls"], key=lambda c: (c["created_utc"] or "", c["hash"])):
        net = "-" if c["net"] is None else f"{100 * c['net']:+.2f}%"
        r = "-" if c["R"] is None else f"{c['R']:+.2f}"
        cl.append(f"| {c['scope']} | {c['forecaster']} | {c['coin'] or 'locked'} | {c['direction'] or '-'} | {c['horizon']} | {c['created_utc'] or '-'} | {c['status']} | "
                  f"{num(c['entry_px'], 4)} | {num(c['exit_px'], 4)} | {net} | {r} |")
    (REPORTS / "calls.md").write_text("\n".join(cl) + "\n")
