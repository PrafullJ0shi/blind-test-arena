"""bta: collect, commit, reveal, score, verify, seed-herd, cycle."""
from __future__ import annotations

import argparse
import json
import sys

from . import candles, report, score, seed
from .adapters import get
from .core import HORIZON_S, PENDING, REVEALS, ROOT, commit_calls, iso, now_utc, parse, read_jsonl, reveal_due
from .verify import git_first_seen, verify


def load_cfg() -> dict:
    return json.loads((ROOT / "forecasters.json").read_text())


def open_keys(now) -> set[tuple]:
    """(forecaster, coin, horizon) of calls still inside their horizon, so we do not stack calls."""
    keys = set()
    srcs = [json.loads(p.read_text()) for p in PENDING.glob("*.json")] if PENDING.exists() else []
    srcs += [r["call"] for r in read_jsonl(REVEALS)[-400:]]
    for c in srcs:
        if parse(c["created_utc"]).timestamp() + HORIZON_S[c["horizon"]] > now.timestamp():
            keys.add((c["forecaster"], c["coin"], c["horizon"]))
    return keys


def collect(now=None) -> tuple[list[dict], list[str]]:
    now = now or now_utc()
    cfg = load_cfg()
    mids = candles.all_mids()
    busy = open_keys(now)
    calls, notes = [], []
    for name, fc in cfg["forecasters"].items():
        if not fc.get("enabled"):
            continue
        try:
            got, n = get(fc["adapter"]).collect({**fc, "version": cfg["version"]}, name, now, cfg["coins"], mids)
        except Exception as e:
            notes.append(f"{name}: adapter failed: {e}")
            continue
        notes += n
        for c in got:
            if (c["forecaster"], c["coin"], c["horizon"]) in busy:
                continue
            calls.append(c)
    return calls, notes


def cmd_collect(a):
    calls, notes = collect()
    print("\n".join(notes))
    print(f"{len(calls)} call(s) would be locked")
    for c in calls:
        print(f"  {c['forecaster']} {c['coin']} {c['direction']} {c['horizon']} ref {c['entry_ref']}")


def cmd_commit(a):
    calls, notes = collect()
    print("\n".join(notes))
    lines = commit_calls(calls, "blind")
    print(f"locked {len(lines)} call(s)")


def cmd_reveal(a):
    r = reveal_due()
    print(f"revealed {len(r)} call(s)")


def prefetch(rows_calls, offline):
    if offline or not rows_calls:
        return
    import time
    now_ms = int(time.time() * 1000)
    by = {}
    for c in rows_calls:
        t0 = int(parse(c["created_utc"]).timestamp() * 1000)
        lo, hi = by.get(c["coin"], (t0, t0))
        by[c["coin"]] = (min(lo, t0), max(hi, t0 + HORIZON_S[c["horizon"]] * 1000))
    for coin, (lo, hi) in by.items():
        for iv, step in candles.INTERVAL_MS.items():
            start = int(max(lo, now_ms - 4900 * step))
            end = min(int(hi) + 6 * step, now_ms)
            if start < end:
                try:
                    candles.fetch(coin, iv, start - step, end)
                except RuntimeError as e:
                    print(f"warning: {coin} {iv} candles not fetched: {e}", file=sys.stderr)


def cmd_score(a):
    if not a.offline:
        prefetch([r["call"] for r in read_jsonl(REVEALS)], False)
    lb = score.leaderboard(offline=a.offline, git_times=git_first_seen() if not a.no_git else None)
    report.write(lb)
    print(f"wrote reports/leaderboard.json, LEADERBOARD.md, calls.md ({lb['status_counts']})")


def cmd_verify(a):
    errors, notes = verify(check_git=not a.no_git)
    for n in notes:
        print("note:", n)
    for e in errors:
        print("ERROR:", e)
    n_c = len(read_jsonl(ROOT / "ledger" / "commits.jsonl"))
    n_r = len(read_jsonl(REVEALS))
    print(f"checked {n_c} commit line(s), {n_r} reveal(s): " + ("OK" if not errors else f"{len(errors)} error(s)"))
    return 1 if errors else 0


def cmd_check_scores(a):
    """Re-grade every call that the committed leaderboard.json shows as graded, from the candle cache only."""
    lb = json.loads((ROOT / "reports" / "leaderboard.json").read_text())
    reveals = {r["hash"]: r["call"] for r in read_jsonl(REVEALS)}
    bad = 0
    n = 0
    for c in lb["calls"]:
        if c["status"] != "graded":
            continue
        n += 1
        g = score.grade_call(reveals[c["hash"]], offline=True)
        if g["status"] != "graded" or abs(g["net"] - c["net"]) > 1e-12 or g["exit_px"] != c["exit_px"] or g["entry_px"] != c["entry_px"]:
            bad += 1
            print("MISMATCH", c["hash"][:12], c["forecaster"], c["horizon"])
    print(f"re-graded {n} call(s) offline: " + ("all match" if not bad else f"{bad} mismatch(es)"))
    return 1 if bad else 0


def cmd_seed(a):
    calls = seed.herd_calls()
    lines = commit_calls(calls, "historical")
    print(f"imported {len(lines)} historical call(s) from Herd's signal log ({len(calls)} read)")


def cmd_cycle(a):
    calls, notes = collect()
    print("\n".join(notes))
    n = len(commit_calls(calls, "blind"))
    r = reveal_due()
    print(f"locked {n}, revealed {len(r)}")
    prefetch([x["call"] for x in read_jsonl(REVEALS)], False)
    lb = score.leaderboard(git_times=git_first_seen() if not a.no_git else None)
    report.write(lb)
    print("scored", lb["status_counts"])


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="bta", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("collect", help="show the calls the adapters would lock now, change nothing").set_defaults(f=cmd_collect)
    sub.add_parser("commit", help="lock calls: hash lines go to ledger/commits.jsonl").set_defaults(f=cmd_commit)
    sub.add_parser("reveal", help="append calls whose horizon has ended to ledger/reveals.jsonl").set_defaults(f=cmd_reveal)
    s = sub.add_parser("score", help="grade every revealed call and write reports/")
    s.add_argument("--offline", action="store_true", help="use only the candle cache in data/candles/")
    s.add_argument("--no-git", action="store_true")
    s.set_defaults(f=cmd_score)
    v = sub.add_parser("verify", help="re-check every hash, the chain and the append-only rule")
    v.add_argument("--no-git", action="store_true")
    v.set_defaults(f=cmd_verify)
    sub.add_parser("check-scores", help="re-grade the committed leaderboard offline and compare").set_defaults(f=cmd_check_scores)
    sub.add_parser("seed-herd", help="import Herd's older signals as historical calls").set_defaults(f=cmd_seed)
    c = sub.add_parser("cycle", help="collect, lock, reveal due calls, score")
    c.add_argument("--no-git", action="store_true")
    c.set_defaults(f=cmd_cycle)
    a = p.parse_args(argv)
    return a.f(a) or 0


if __name__ == "__main__":
    sys.exit(main())
