"""Fill the block between <!--STATS--> and <!--/STATS--> in README.md from reports/leaderboard.json."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
lb = json.loads((ROOT / "reports" / "leaderboard.json").read_text())
sc, cn = lb["status_counts"], lb["counts"]
big = [r for r in lb["table"] if r["scope"] == "historical" and r["n_indep"] >= 30]
rows = ["| Forecaster (historical) | Horizon | Calls | Independent | Hit rate | Mean net | p binomial | p permutation | Verdict |", "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |"]
for r in big:
    rows.append(f"| {r['forecaster']} | {r['horizon']} | {r['n']} | {r['n_indep']} | {100*r['hit_rate']:.0f}% | {r['mean_net_pct']:+.2f}% | {r['p_binomial']:.3f} | {r['p_permutation']:.3f} | {r['verdict']} |")
block = [
    f"Ledger: {sum(cn.values())} calls. Blind {cn['blind']}, historical {cn['historical']}, late {cn['late']}. "
    f"Graded {sc['graded']}, horizon not reached {sc['open'] + sc['locked']}, waiting for candle data {sc['pending']}, forfeit {sc['forfeit']}.", "",
    "Blind calls that have reached their horizon: " + str(sum(r["n"] for r in lb["table"] if r["scope"] == "blind")) + ". No blind verdict is possible until a cell has 30 independent calls.", "",
    "Historical cells with at least 30 independent calls (the only ones a test can be run on):", "",
] + rows
text = (ROOT / "README.md").read_text()
text = re.sub(r"<!--STATS-->.*<!--/STATS-->", "<!--STATS-->\n" + "\n".join(block) + "\n<!--/STATS-->", text, flags=re.S)
(ROOT / "README.md").write_text(text)
print("README stats updated")
