"""Draw every figure from reports/leaderboard.json, in a light and a dark version.

    python scripts/make_figures.py

Editorial SVG: one accent, no shadows, right-angle connectors only, structural geometry on a 4 px grid.
Handwritten notes are the finished PNGs in docs/hand/ (made with Ductus; see scripts/render_hand.py).
"""
from __future__ import annotations

import base64
import json
from pathlib import Path
from struct import unpack

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "img"
PAL = {
    "light": dict(paper="#F6F2EA", paper2="#EDE7DA", ink="#1B1A18", muted="#5D5A53", rule="#D2CBBC", accent="#A3123A", tint="#A3123A14"),
    "dark": dict(paper="#141311", paper2="#1E1C19", ink="#EFEAE0", muted="#A9A398", rule="#3A3731", accent="#E2486E", tint="#E2486E1F"),
}
SERIF = "'Source Serif 4', Georgia, 'Times New Roman', serif"
SANS = "'IBM Plex Sans', 'Helvetica Neue', Arial, sans-serif"


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;")


def text(x, y, s, size=13, fill="#000", family=SANS, weight=400, anchor="start", extra=""):
    return f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" {extra}>{esc(s)}</text>'


def hand(name, theme, x, y, w):
    b = (ROOT / "docs" / "hand" / f"{name}-{theme}.png").read_bytes()
    pw, ph = unpack(">II", b[16:24])
    return (f'<image x="{x}" y="{y}" width="{w}" height="{w * ph / pw:.1f}" href="data:image/png;base64,{base64.b64encode(b).decode()}"/>')


def head(slug, title, desc, w, h, c):
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="{slug}-title {slug}-desc">',
        f'<title id="{slug}-title">{esc(title)}</title>', f'<desc id="{slug}-desc">{esc(desc)}</desc>',
        "<defs>",
        f'<marker id="{slug}-ar" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="{c["muted"]}"/></marker>',
        f'<marker id="{slug}-ara" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="{c["accent"]}"/></marker>',
        "</defs>", f'<rect width="{w}" height="{h}" fill="{c["paper"]}"/>',
    ]


def banner(theme, lb):
    c = PAL[theme]
    W, H = 1264, 240
    o = head(f"banner-{theme}", "Blind Test Arena", "A forecast is hashed and pushed before the outcome exists, then graded at 1 hour, 4 hours and 24 hours after fees.", W, H, c)
    o.append(text(32, 88, "Blind Test Arena", 40, c["ink"], SERIF, 600))
    o.append(text(32, 124, "Calls are locked before the outcome exists and graded after fees. Losses stay on the page.", 17, c["muted"], SERIF))
    # a time axis: lock, then three horizons
    y = 184
    x0, x1 = 32, 760
    o.append(f'<line x1="{x0}" y1="{y}" x2="{x1}" y2="{y}" stroke="{c["ink"]}" stroke-width="1.5"/>')
    span = x1 - x0
    marks = [(x0, "LOCK", True), (x0 + span // 24, "1H", False), (x0 + span // 6, "4H", False), (x1, "24H", False)]
    for x, lab, acc in marks:
        col = c["accent"] if acc else c["ink"]
        o.append(f'<line x1="{x}" y1="{y-8}" x2="{x}" y2="{y+8}" stroke="{col}" stroke-width="{3 if acc else 1.5}"/>')
        o.append(text(x, y - 16 if acc else y + 28, lab, 11, c["accent"] if acc else c["muted"], SANS, 500, "start" if acc else "middle", 'letter-spacing="0.06em"'))
    cnt = lb["counts"]
    o.append(text(856, 76, "ON THE LEDGER", 11, c["muted"], SANS, 500, "start", 'letter-spacing="0.06em"'))
    o.append(text(856, 120, f"{cnt['blind']} blind", 24, c["accent"], SERIF, 600))
    o.append(text(1016, 120, f"{cnt['historical']} historical", 24, c["ink"], SERIF, 600))
    o.append(text(856, 148, "Blind calls are still waiting for their horizon.", 13, c["muted"]))
    o.append(text(856, 168, "Historical calls never count toward a verdict.", 13, c["muted"]))
    o.append("</svg>")
    return "\n".join(o)


def architecture(theme):
    c = PAL[theme]
    slug = f"arch-{theme}"
    W, H = 1264, 408
    o = head(slug, "How a call moves through the arena", "Forecaster output becomes a call, is hashed and pushed, is revealed after its horizon, graded on public candles and ranked. A verifier re-checks the ledger.", W, H, c)
    o.append(text(32, 36, "How a call moves", 24, c["ink"], SERIF, 600))
    bw, bh, y = 160, 80, 112
    xs = [32, 232, 432, 632, 832, 1032]
    names = [("Forecaster", "Herd, sentiment,", "Crowd Crack, Copy-Lag"), ("Adapter", "own rule fires,", "one JSON call"), ("Lock", "SHA-256, pushed within", "5 minutes of the call"),
             ("Reveal", "after 1h, 4h or 24h,", "hash re-checked"), ("Score", "public candles,", "13 bps costs"), ("Leaderboard", "hit rate, mean R,", "chance test")]
    cy = y + bh // 2
    for i in range(5):
        acc = i == 1
        col = c["accent"] if acc else c["muted"]
        o.append(f'<line x1="{xs[i]+bw}" y1="{cy}" x2="{xs[i+1]}" y2="{cy}" stroke="{col}" stroke-width="{2 if acc else 1.5}" marker-end="url(#{slug}-{"ara" if acc else "ar"})"/>')
    for i, (n, a, b) in enumerate(names):
        focal = i == 2
        o.append(f'<rect x="{xs[i]}" y="{y}" width="{bw}" height="{bh}" rx="4" fill="{c["tint"] if focal else c["paper"]}" stroke="{c["accent"] if focal else c["ink"]}" stroke-width="{2 if focal else 1.5}"/>')
        o.append(text(xs[i] + 16, y + 28, n, 16, c["accent"] if focal else c["ink"], SANS, 600))
        o.append(text(xs[i] + 16, y + 48, a, 11, c["muted"]))
        o.append(text(xs[i] + 16, y + 64, b, 11, c["muted"]))
    # verifier below, reading commits and reveals
    vx, vy = 432, 272
    o.append(f'<path d="M {xs[2]+bw//2} {y+bh} V {vy}" stroke="{c["muted"]}" stroke-width="1.5" stroke-dasharray="4,3" fill="none" marker-end="url(#{slug}-ar)"/>')
    o.append(f'<path d="M {xs[3]+bw//2} {y+bh} V {vy-16} H {vx+bw-24} V {vy}" stroke="{c["muted"]}" stroke-width="1.5" stroke-dasharray="4,3" fill="none" marker-end="url(#{slug}-ar)"/>')
    o.append(f'<rect x="{vx}" y="{vy}" width="360" height="64" rx="4" fill="{c["paper"]}" stroke="{c["rule"]}" stroke-width="1.5"/>')
    o.append(text(vx + 16, vy + 28, "Verifier", 16, c["ink"], SANS, 600))
    o.append(text(vx + 16, vy + 48, "every hash, the chain, append only rule", 11, c["muted"]))
    o.append(hand("lock", theme, 868, 268, 300))
    ly = H - 24
    o.append(f'<rect x="32" y="{ly}" width="16" height="12" rx="2" fill="{c["paper"]}" stroke="{c["ink"]}" stroke-width="1.5"/>')
    o.append(text(56, ly + 11, "step", 11, c["muted"]))
    o.append(f'<rect x="112" y="{ly}" width="16" height="12" rx="2" fill="{c["tint"]}" stroke="{c["accent"]}" stroke-width="2"/>')
    o.append(text(136, ly + 11, "the step nobody can edit later", 11, c["muted"]))
    o.append("</svg>")
    return "\n".join(o)


def cells(lb, scope, forecasters=None):
    return [r for r in lb["table"] if r["scope"] == scope and (forecasters is None or r["forecaster"] in forecasters)]


def dotplot(theme, lb):
    """Hit rate with 95% interval per historical cell. Hollow when fewer than 30 independent calls."""
    c = PAL[theme]
    slug = f"dots-{theme}"
    rows = sorted(cells(lb, "historical"), key=lambda r: (r["forecaster"], ["1h", "4h", "24h"].index(r["horizon"])))
    rh = 24
    W, top = 1264, 88
    H = top + rh * len(rows) + 80
    o = head(slug, "Hit rate by forecaster and horizon, historical calls", "Each row is one forecaster and horizon with its hit rate and 95 percent interval. All intervals cross 50 percent or rest on too few independent calls. These calls are historical, not blind.", W, H, c)
    o.append(text(32, 36, "Hit rate, historical calls, not blind", 24, c["ink"], SERIF, 600))
    x0, x1 = 400, 880
    X = lambda v: x0 + v * (x1 - x0)
    o.append(f'<rect x="{x0}" y="{top-8}" width="{x1-x0}" height="{rh*len(rows)+8}" fill="{c["paper2"]}"/>')
    o.append(f'<line x1="{X(0.5)}" y1="{top-8}" x2="{X(0.5)}" y2="{top+rh*len(rows)}" stroke="{c["ink"]}" stroke-width="1.5"/>')
    for v in (0, 0.25, 0.75, 1.0):
        o.append(f'<line x1="{X(v)}" y1="{top-8}" x2="{X(v)}" y2="{top+rh*len(rows)}" stroke="{c["rule"]}" stroke-width="1"/>')
    for v, lab in ((0, "0%"), (0.25, "25%"), (0.5, "50% = coin flip"), (0.75, "75%"), (1.0, "100%")):
        o.append(text(X(v), top - 16, lab, 11, c["muted"], SANS, 500, "middle"))
    prev = None
    for i, r in enumerate(rows):
        y = top + i * rh + rh // 2
        if r["forecaster"] != prev:
            o.append(text(32, y + 4, r["forecaster"], 13, c["ink"], SANS, 600))
            prev = r["forecaster"]
        o.append(text(240, y + 4, r["horizon"], 13, c["muted"], SANS, 400))
        lo, hi = r["hit_ci95"]
        big = r["n_indep"] >= 30
        o.append(f'<line x1="{X(lo):.1f}" y1="{y}" x2="{X(hi):.1f}" y2="{y}" stroke="{c["ink"]}" stroke-width="1.5"/>')
        h = r["hit_rate"] or 0
        o.append(f'<circle cx="{X(h):.1f}" cy="{y}" r="4" fill="{c["ink"] if big else c["paper"]}" stroke="{c["ink"]}" stroke-width="1.5"/>')
        o.append(text(920, y + 4, f"n {r['n']}, independent {r['n_indep']}", 12, c["muted"]))
    ly = top + rh * len(rows) + 24
    o.append(f'<circle cx="40" cy="{ly+6}" r="4" fill="{c["ink"]}" stroke="{c["ink"]}" stroke-width="1.5"/>')
    o.append(text(52, ly + 10, "30 or more independent calls", 11, c["muted"]))
    o.append(f'<circle cx="260" cy="{ly+6}" r="4" fill="{c["paper"]}" stroke="{c["ink"]}" stroke-width="1.5"/>')
    o.append(text(272, ly + 10, "fewer than 30, no verdict possible", 11, c["muted"]))
    o.append(hand("hist", theme, 1000, 24, 240))
    o.append(text(32, H - 12, "Source: reports/leaderboard.json, scoring v1, 13 bps costs. Interval is Wilson 95%.", 11, c["muted"]))
    o.append("</svg>")
    return "\n".join(o)


def strip(theme, lb, horizon="4h"):
    """Every historical call at one horizon as a dot, net return after costs. Losses are as visible as wins."""
    c = PAL[theme]
    slug = f"strip-{theme}"
    fs = ["herd:fresh_entry", "herd:entry_copy", "herd:live_call", "herd:persistent_lean"]
    calls = [x for x in lb["calls"] if x["scope"] == "historical" and x["horizon"] == horizon and x["status"] == "graded"]
    rh, top = 56, 96
    W, H = 1264, top + rh * len(fs) + 72
    o = head(slug, f"Net return of every historical call at {horizon}", "One dot per call, net return after costs, one row per Herd signal type. Losses and wins are drawn the same. The mean is marked in the accent colour.", W, H, c)
    o.append(text(32, 36, f"Every call, net return at {horizon}", 24, c["ink"], SERIF, 600))
    x0, x1, lim = 304, 984, 0.06
    X = lambda v: x0 + (max(-lim, min(lim, v)) + lim) / (2 * lim) * (x1 - x0)
    for v in (-0.06, -0.03, 0, 0.03, 0.06):
        o.append(f'<line x1="{X(v)}" y1="{top-16}" x2="{X(v)}" y2="{top+rh*len(fs)-8}" stroke="{c["ink"] if v == 0 else c["rule"]}" stroke-width="{1.5 if v == 0 else 1}"/>')
        o.append(text(X(v), top - 24, f"{100*v:+.0f}%" if v else "0", 11, c["muted"], SANS, 500, "middle"))
    for i, f in enumerate(fs):
        y = top + i * rh + rh // 2 - 8
        rs = [x for x in calls if x["forecaster"] == f]
        o.append(text(32, y + 4, f, 13, c["ink"], SANS, 600))
        o.append(text(32, y + 20, f"{len(rs)} calls", 11, c["muted"]))
        for j, x in enumerate(sorted(rs, key=lambda x: x["net"])):
            o.append(f'<circle cx="{X(x["net"]):.1f}" cy="{y + ((j % 5) - 2) * 4}" r="2.5" fill="{c["ink"]}" fill-opacity="0.55"/>')
        if rs:
            m = sum(x["net"] for x in rs) / len(rs)
            o.append(f'<line x1="{X(m):.1f}" y1="{y-20}" x2="{X(m):.1f}" y2="{y+20}" stroke="{c["accent"]}" stroke-width="3"/>')
    o.append(text(32, H - 12, "Dots beyond 6% are drawn at the edge. Source: reports/leaderboard.json. Historical, not blind. Accent bar is the mean.", 11, c["muted"]))
    o.append(hand("losses", theme, 1000, 24, 240))
    o.append("</svg>")
    return "\n".join(o)


def main():
    lb = json.loads((ROOT / "reports" / "leaderboard.json").read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    for theme in PAL:
        for name, fn in (("banner", banner), ("architecture", architecture), ("dots", dotplot), ("strip", strip)):
            (OUT / f"{name}-{theme}.svg").write_text(fn(theme, lb) if name != "architecture" else fn(theme))
    print("wrote figures in", OUT)


if __name__ == "__main__":
    main()
