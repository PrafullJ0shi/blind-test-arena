import json
import subprocess
from datetime import datetime, timedelta, timezone

import pytest

NOW = datetime(2026, 12, 4, 10, 0, 0, tzinfo=timezone.utc)


def mk(core, **kw):
    c = {"forecaster": "t", "coin": "SOL", "direction": "long", "horizon": "1h", "entry_ref": 100.0,
         "created_utc": core.iso(NOW), "rule_version": "v1", "nonce": core.new_nonce()}
    c.update(kw)
    return c


def test_hash_is_stable_and_order_free(arena):
    from bta import core
    a = {"b": 1, "a": 2}
    assert core.call_hash(a) == core.call_hash({"a": 2, "b": 1})
    assert core.call_hash(a) != core.call_hash({"a": 2, "b": 2})


def test_commit_hides_content_and_chains(arena):
    from bta import core
    lines = core.commit_calls([mk(core), mk(core, direction="short")], "blind", core.iso(NOW))
    assert len(lines) == 2
    text = (arena / "ledger" / "commits.jsonl").read_text()
    assert "SOL" not in text and "short" not in text          # direction and coin stay hidden until reveal
    assert lines[1]["prev"] == lines[0]["chain"]
    assert len(list((arena / "pending").glob("*.json"))) == 2


def test_reveal_waits_for_horizon(arena):
    from bta import core
    core.commit_calls([mk(core)], "blind", core.iso(NOW))
    assert core.reveal_due(NOW + timedelta(minutes=59)) == []
    r = core.reveal_due(NOW + timedelta(hours=1, seconds=1))
    assert len(r) == 1 and not list((arena / "pending").glob("*.json"))


def test_verify_catches_edited_reveal(arena):
    from bta import core, verify
    core.commit_calls([mk(core)], "blind", core.iso(NOW))
    core.reveal_due(NOW + timedelta(hours=2))
    assert verify.verify(check_git=False)[0] == []
    p = arena / "ledger" / "reveals.jsonl"
    row = json.loads(p.read_text())
    row["call"]["direction"] = "short"                          # edit after the fact
    p.write_text(json.dumps(row) + "\n")
    errs, _ = verify.verify(check_git=False)
    assert any("does not hash" in e for e in errs)


def test_verify_catches_broken_chain(arena):
    from bta import core, verify
    core.commit_calls([mk(core), mk(core)], "blind", core.iso(NOW))
    p = arena / "ledger" / "commits.jsonl"
    rows = [json.loads(x) for x in p.read_text().splitlines()]
    rows[0]["committed_utc"] = "2026-12-04T09:00:00Z"
    p.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    assert any("chain" in e for e in verify.verify(check_git=False)[0])


def test_append_only_against_git(arena):
    from bta import core, verify
    def git(*a):
        subprocess.run(["git", *a], cwd=arena, check=True, capture_output=True)
    git("init", "-q"); git("config", "user.email", "t@t"); git("config", "user.name", "t")
    core.commit_calls([mk(core)], "blind", core.iso(NOW))
    git("add", "-A"); git("commit", "-qm", "one")
    core.commit_calls([mk(core)], "blind", core.iso(NOW))
    git("add", "-A"); git("commit", "-qm", "two")
    assert verify.verify()[0] == []
    p = arena / "ledger" / "commits.jsonl"
    lines = p.read_text().splitlines()
    p.write_text("\n".join(lines[1:]) + "\n")                   # delete the first call
    git("add", "-A"); git("commit", "-qm", "delete a call")
    errs, _ = verify.verify()
    assert any("changed or removed" in e for e in errs)


def test_late_commit_is_not_blind(arena):
    from bta import core, score
    c = mk(core)
    core.commit_calls([c], "blind", core.iso(NOW + timedelta(minutes=10)))
    core.reveal_due(NOW + timedelta(hours=3))
    rows = score.build_rows(offline=True, now=NOW + timedelta(hours=3))
    assert rows[0]["scope"] == "late"


def test_unrevealed_call_is_forfeit(arena):
    from bta import core, score
    core.commit_calls([mk(core)], "blind", core.iso(NOW))
    rows = score.build_rows(offline=True, now=NOW + timedelta(days=3))
    assert rows[0]["status"] == "forfeit" and rows[0]["R"] == -1.0 and rows[0]["win"] is False
    rows = score.build_rows(offline=True, now=NOW + timedelta(minutes=5))
    assert rows[0]["status"] == "locked"


def fake_candles(arena, coin, start, n, f):
    d = arena / "data" / "candles"
    d.mkdir(parents=True, exist_ok=True)
    with (d / f"{coin}_1m.jsonl").open("w") as fh:
        for i in range(n):
            t = start + i * 60_000
            fh.write(json.dumps({"t": t, "o": f(i), "h": f(i), "l": f(i), "c": f(i)}) + "\n")


def test_grade_long_and_short_with_costs(arena):
    from bta import core, score
    start = int(NOW.timestamp() * 1000)
    fake_candles(arena, "SOL", start, 200, lambda i: 100.0 + i * 0.1)     # +6 over 60 candles
    g = score.grade_call(mk(core), offline=True)
    assert g["status"] == "graded" and g["interval"] == "1m"
    assert g["entry_px"] == pytest.approx(100.0) and g["exit_px"] == pytest.approx(106.0)
    assert g["gross"] == pytest.approx(0.06)
    assert g["net"] == pytest.approx(0.06 - 0.0013)
    assert g["R"] == pytest.approx((0.06 - 0.0013) / 0.005)
    s = score.grade_call(mk(core, direction="short"), offline=True)
    assert s["gross"] == pytest.approx(-0.06)
    assert s["win"] is False


def test_grade_is_pending_without_candles(arena):
    from bta import core, score
    assert score.grade_call(mk(core), offline=True)["status"] == "pending"


def test_stats_known_values():
    from bta import stats
    assert stats.binom_two_sided(5, 10) == pytest.approx(1.0)
    assert stats.binom_two_sided(9, 10) == pytest.approx(22 / 1024, rel=1e-6)
    lo, hi = stats.wilson(50, 100)
    assert 0.40 < lo < 0.41 and 0.59 < hi < 0.60
    # a forecaster who is always right has a small permutation p, a coin flipper does not
    assert stats.signflip_p([0.01] * 20, 0.0013, 0.01 - 0.0013) < 0.001
    assert stats.signflip_p([0.01, -0.01] * 10, 0.0013, -0.0013) > 0.5


def test_verdict_small_n_is_not_chance_proof():
    from bta import score
    v = score.verdict(12, 0.0002, 0.0001, 1.0, 0.02, 0.05)
    assert v.startswith("not distinguishable from chance") and "12" in v
    assert score.verdict(40, 0.001, 0.001, 0.7, 0.01, 0.05).startswith("distinguishable from chance, positive")
    assert score.verdict(40, 0.001, 0.001, 0.3, -0.01, 0.05).startswith("distinguishable from chance, worse")
    assert score.verdict(40, 0.5, 0.5, 0.52, 0.0, 0.05) == "not distinguishable from chance"


def test_independent_keeps_calls_a_horizon_apart(arena):
    from bta import core, score
    rows = [{"created_utc": core.iso(NOW + timedelta(minutes=m)), "coin": "SOL", "horizon": "1h"} for m in (0, 20, 59, 61, 130)]
    assert len(score.independent(rows)) == 3


def test_seed_marks_everything_historical(arena, tmp_path, monkeypatch):
    from bta import core
    d = tmp_path / "herd"
    d.mkdir()
    (d / "signal_log.json").write_text(json.dumps({"rows": [{"id": "x1", "t_ms": 1796000000000, "coin": "SOL", "side": "SHORT",
                                                              "type": "fresh_entry", "mark": 70.0}]}))
    (d / "calls.json").write_text(json.dumps({"calls": []}))
    monkeypatch.setenv("BTA_HERD_DIR", str(d))
    import importlib, bta.seed as seed
    importlib.reload(seed)
    calls = seed.herd_calls()
    assert len(calls) == 3 and all(c["rule_version"] == "historical" for c in calls)
    lines = core.commit_calls(calls, "historical")
    assert all(l["mode"] == "historical" for l in lines)
    assert len(core.read_jsonl(core.REVEALS)) == 3


def test_open_call_is_not_graded_before_horizon(arena):
    from bta import core, score
    start = int(NOW.timestamp() * 1000)
    fake_candles(arena, "SOL", start, 200, lambda i: 100.0)
    assert score.grade_call(mk(core), offline=True, now=NOW + timedelta(minutes=30))["status"] == "open"
    assert score.grade_call(mk(core), offline=True, now=NOW + timedelta(minutes=61))["status"] == "graded"
