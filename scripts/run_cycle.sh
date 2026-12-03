#!/usr/bin/env bash
# One cycle of the arena. Run it every hour (box routine or cron), shortly after the meters refresh.
#   1. lock new calls and push the hashes at once (the lock must reach GitHub before any outcome exists)
#   2. reveal calls whose horizon has ended, grade everything, rebuild reports/, push
# Read only toward the exchange: public candles and mid prices. No keys, no orders.
set -euo pipefail
cd "$(dirname "$0")/.."
BTA="${BTA:-.venv/bin/bta}"
stamp=$(date -u +%Y-%m-%dT%H:%MZ)

nice -n 10 "$BTA" commit
if [[ -n "$(git status --porcelain ledger/commits.jsonl)" ]]; then
  git add ledger/commits.jsonl
  git commit -q -m "Lock calls at $stamp"
  git push -q origin HEAD:main
fi

nice -n 10 "$BTA" reveal
nice -n 10 "$BTA" score
.venv/bin/python scripts/make_figures.py
.venv/bin/python scripts/readme_stats.py
.venv/bin/python scripts/build_site.py
"$BTA" verify
git add ledger data reports docs/img README.md site/data site/img
if [[ -n "$(git status --porcelain)" ]]; then
  git commit -q -m "Reveal and grade at $stamp"
  git push -q origin HEAD:main
fi
