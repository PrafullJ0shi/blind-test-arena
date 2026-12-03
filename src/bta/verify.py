"""Re-check every hash, the chain, the append-only rule against git history, and the lock window."""
from __future__ import annotations

import json
import subprocess
from datetime import datetime

from .core import (COMMITS, GIT_WINDOW_S, HORIZON_S, LOCK_WINDOW_S, REVEALS, ROOT, call_hash, chain_hash, parse,
                   read_jsonl, validate_call)


def _git(*args: str) -> str | None:
    try:
        r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True)
        return r.stdout
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def file_versions(rel: str) -> list[tuple[str, float, list[str]]]:
    """Every committed version of a file: (commit, committer time, lines), oldest first."""
    log = _git("log", "--reverse", "--format=%H %ct", "--", rel)
    if not log:
        return []
    out = []
    for line in log.splitlines():
        sha, ct = line.split()
        body = _git("show", f"{sha}:{rel}")
        if body is None:      # file removed in that commit
            out.append((sha, float(ct), []))
        else:
            out.append((sha, float(ct), [x for x in body.splitlines() if x.strip()]))
    return out


def git_first_seen() -> dict[str, float] | None:
    """Map call hash to the committer time of the first git commit whose commits.jsonl held it."""
    vs = file_versions("ledger/commits.jsonl")
    if not vs:
        return None
    seen: dict[str, float] = {}
    for sha, ct, lines in vs:
        for ln in lines:
            h = json.loads(ln)["hash"]
            seen.setdefault(h, ct)
    return seen


def verify(check_git: bool = True) -> tuple[list[str], list[str]]:
    """Return (errors, notes). Any error means the ledger cannot be trusted."""
    errors, notes = [], []
    commits, reveals = read_jsonl(COMMITS), read_jsonl(REVEALS)
    prev = "0" * 64
    hashes = set()
    for i, c in enumerate(commits):
        if c["seq"] != i:
            errors.append(f"commits line {i}: seq is {c['seq']}")
        if c["prev"] != prev:
            errors.append(f"commits line {i}: prev does not match the line before")
        if chain_hash(c["prev"], c["hash"], c["committed_utc"], c["forecaster"], c["horizon"]) != c["chain"]:
            errors.append(f"commits line {i}: chain hash is wrong")
        if c["hash"] in hashes:
            errors.append(f"commits line {i}: duplicate hash")
        hashes.add(c["hash"])
        prev = c["chain"]
    cm = {c["hash"]: c for c in commits}
    seen = set()
    for j, r in enumerate(reveals):
        h = r["hash"]
        if h in seen:
            errors.append(f"reveals line {j}: hash revealed twice")
        seen.add(h)
        if h not in cm:
            errors.append(f"reveals line {j}: no commit for this hash")
            continue
        call = r["call"]
        if call_hash(call) != h:
            errors.append(f"reveals line {j}: call does not hash to the committed value")
        c = cm[h]
        if (call["forecaster"], call["horizon"]) != (c["forecaster"], c["horizon"]):
            errors.append(f"reveals line {j}: forecaster or horizon differs from the commit")
        problems = validate_call(call)
        if problems:
            errors.append(f"reveals line {j}: {problems}")
        if c["mode"] == "blind":
            lag = parse(c["committed_utc"]).timestamp() - parse(call["created_utc"]).timestamp()
            if not 0 <= lag <= LOCK_WINDOW_S:
                notes.append(f"{h[:10]} is late: committed {lag:.0f}s after created_utc (not counted as blind)")
            end = parse(call["created_utc"]).timestamp() + HORIZON_S[call["horizon"]]
            if parse(r["revealed_utc"]).timestamp() < end:
                errors.append(f"reveals line {j}: revealed before the horizon ended")
    if check_git:
        for rel, label in (("ledger/commits.jsonl", "commits"), ("ledger/reveals.jsonl", "reveals")):
            vs = file_versions(rel)
            if not vs:
                notes.append(f"no git history for {rel}; append-only check skipped")
                continue
            for (s0, _, a), (s1, _, b) in zip(vs, vs[1:]):
                if b[: len(a)] != a:
                    errors.append(f"{label}: commit {s1[:8]} changed or removed lines that commit {s0[:8]} had")
            if _git("status", "--porcelain", "--", rel):
                notes.append(f"{rel} has uncommitted changes; the append-only check covers committed versions only")
        fs = git_first_seen()
        if fs:
            for c in commits:
                if c["mode"] == "blind" and c["hash"] in fs and c["hash"] in {r["hash"] for r in reveals}:
                    call = next(r["call"] for r in reveals if r["hash"] == c["hash"])
                    lag = fs[c["hash"]] - parse(call["created_utc"]).timestamp()
                    if lag > GIT_WINDOW_S:
                        notes.append(f"{c['hash'][:10]} first reached git {lag:.0f}s after created_utc (not counted as blind)")
    return errors, notes
