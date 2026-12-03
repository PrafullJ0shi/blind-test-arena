"""Call format, hashing and the two append-only ledger files."""
from __future__ import annotations

import hashlib
import json
import os
import secrets
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(os.environ.get("BTA_ROOT", Path(__file__).resolve().parents[2]))
LEDGER = ROOT / "ledger"
COMMITS = LEDGER / "commits.jsonl"
REVEALS = LEDGER / "reveals.jsonl"
PENDING = ROOT / "pending"

HORIZON_S = {"1h": 3600, "4h": 4 * 3600, "24h": 24 * 3600}
LOCK_WINDOW_S = 300        # commit within 5 minutes of created_utc
GIT_WINDOW_S = 900         # first git commit within 15 minutes of created_utc
REVEAL_GRACE_S = 24 * 3600  # reveal within 24 h after the horizon ends
REQUIRED = ("forecaster", "coin", "direction", "horizon", "entry_ref", "created_utc", "rule_version", "nonce")
MODES = ("blind", "historical")


def now_utc() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse(ts: str) -> datetime:
    return datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def ms(ts: str) -> int:
    return int(parse(ts).timestamp() * 1000)


def canonical(call: dict) -> str:
    return json.dumps(call, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def call_hash(call: dict) -> str:
    return hashlib.sha256(canonical(call).encode("utf-8")).hexdigest()


def chain_hash(prev: str, h: str, committed_utc: str, forecaster: str, horizon: str) -> str:
    return hashlib.sha256(f"{prev}{h}{committed_utc}{forecaster}{horizon}".encode()).hexdigest()


def new_nonce() -> str:
    return secrets.token_hex(16)


def validate_call(call: dict) -> list[str]:
    """Return a list of problems. An empty list means the call is well formed."""
    bad = [f"missing {k}" for k in REQUIRED if k not in call]
    if bad:
        return bad
    if call["direction"] not in ("long", "short"):
        bad.append("direction must be long or short")
    if call["horizon"] not in HORIZON_S:
        bad.append("horizon must be 1h, 4h or 24h")
    try:
        parse(call["created_utc"])
    except ValueError:
        bad.append("created_utc must look like 2026-12-04T10:00:00Z")
    if not isinstance(call["entry_ref"], (int, float)) or call["entry_ref"] <= 0:
        bad.append("entry_ref must be a positive number")
    if "confidence" in call and not (call["confidence"] is None or 0.5 <= call["confidence"] <= 1.0):
        bad.append("confidence must be between 0.5 and 1.0")
    if not isinstance(call["nonce"], str) or len(call["nonce"]) < 16:
        bad.append("nonce must be a random string of at least 16 characters")
    return bad


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]


def append_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        for r in rows:
            f.write(json.dumps(r, sort_keys=True, separators=(",", ":")) + "\n")


def commit_calls(calls: list[dict], mode: str = "blind", committed_utc: str | None = None) -> list[dict]:
    """Hash each call, append the hash lines to commits.jsonl and keep the full call in pending/.

    For historical mode the call is revealed at once. Returns the commit lines written.
    """
    assert mode in MODES
    existing = read_jsonl(COMMITS)
    prev = existing[-1]["chain"] if existing else "0" * 64
    seq = len(existing)
    seen = {c["hash"] for c in existing}
    ts = committed_utc or iso(now_utc())
    lines, reveals = [], []
    for call in calls:
        problems = validate_call(call)
        if problems:
            raise ValueError(f"bad call {call.get('forecaster')}: {problems}")
        h = call_hash(call)
        if h in seen:
            continue
        seen.add(h)
        chain = chain_hash(prev, h, ts, call["forecaster"], call["horizon"])
        line = {"seq": seq, "hash": h, "forecaster": call["forecaster"], "horizon": call["horizon"],
                "mode": mode, "committed_utc": ts, "prev": prev, "chain": chain}
        lines.append(line)
        if mode == "historical":
            reveals.append({"hash": h, "revealed_utc": ts, "call": call})
        else:
            PENDING.mkdir(parents=True, exist_ok=True)
            (PENDING / f"{h}.json").write_text(canonical(call))
        prev, seq = chain, seq + 1
    append_jsonl(COMMITS, lines)
    append_jsonl(REVEALS, reveals)
    return lines


def reveal_due(now: datetime | None = None) -> list[dict]:
    """Append the full call for every pending hash whose horizon has ended."""
    now = now or now_utc()
    revealed = {r["hash"] for r in read_jsonl(REVEALS)}
    out = []
    for c in read_jsonl(COMMITS):
        if c["hash"] in revealed or c["mode"] != "blind":
            continue
        p = PENDING / f"{c['hash']}.json"
        if not p.exists():
            continue
        call = json.loads(p.read_text())
        end = parse(call["created_utc"]).timestamp() + HORIZON_S[call["horizon"]]
        if now.timestamp() >= end:
            out.append({"hash": c["hash"], "revealed_utc": iso(now), "call": call})
    append_jsonl(REVEALS, out)
    for r in out:
        (PENDING / f"{r['hash']}.json").unlink(missing_ok=True)
    return out
