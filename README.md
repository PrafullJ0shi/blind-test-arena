<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/img/banner-dark.svg">
    <img alt="Blind Test Arena: calls are locked before the outcome exists and graded after fees" src="docs/img/banner-light.svg" width="100%">
  </picture>
</p>

<p align="center">
  <a href="PREREGISTRATION.md"><img alt="Status: no verdict yet" src="https://img.shields.io/badge/verdict-none%20yet-A3123A"></a>
  <a href="PREREGISTRATION.md#grading-scoring-v1"><img alt="Scoring version v1, 13 bps costs" src="https://img.shields.io/badge/scoring-v1%2C%2013%20bps-1B1A18"></a>
  <img alt="Data: public only, read-only" src="https://img.shields.io/badge/data-public%20only%2C%20read--only-5D5A53">
  <img alt="Python 3.10 and up, no dependencies" src="https://img.shields.io/badge/python-3.10%2B%2C%20no%20deps-5D5A53">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-5D5A53"></a>
</p>

# Blind Test Arena

A public ledger of forecasts for Hyperliquid perpetuals, and a fixed script that grades them. A forecaster writes a call (coin, direction, horizon, entry price, time). The call is hashed with SHA-256 and the hash is pushed to this repo **before** the outcome exists. After the horizon (1 hour, 4 hours or 24 hours) the full call is revealed, the hash is re-checked, and the call is graded on public candles after fees and slippage. The leaderboard shows hit rate, mean R, calibration and a plain "not distinguishable from chance" flag when there are too few calls. Losses stay on the page and nothing is deleted.

It is the proof layer for the rest of my perps research: [Herd of Top Traders](https://github.com/PrafullJ0shi/herd-of-top-traders), the [sentiment meter](https://github.com/PrafullJ0shi/perps-sentiment-meter), Crowd Crack and Copy-Lag Lab (the last two are being built and have no calls yet). It places no orders, holds no keys and reads only public data. **No forecaster here has shown an edge.** Nothing here is advice.

**Live page:** https://prafullj0shi.github.io/blind-test-arena/

## Where it stands

<!--STATS-->
Ledger: 1155 calls. Blind 9, historical 1146, late 0. Graded 1005, horizon not reached 149, waiting for candle data 1, forfeit 0.

Blind calls that have reached their horizon: 0. No blind verdict is possible until a cell has 30 independent calls.

Historical cells with at least 30 independent calls (the only ones a test can be run on):

| Forecaster (historical) | Horizon | Calls | Independent | Hit rate | Mean net | p binomial | p permutation | Verdict |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| herd:fresh_entry | 1h | 335 | 96 | 47% | -0.05% | 0.082 | 0.619 | not distinguishable from chance |
| herd:fresh_entry | 4h | 318 | 37 | 49% | +0.04% | 0.188 | 0.226 | not distinguishable from chance |
<!--/STATS-->

The historical rows are Herd's older logged signals, imported after their outcomes existed. They are there to show that the grading works on real signals, not to prove anything. The blind calls are the ones that count, and they are still waiting for their horizons.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/img/dots-dark.svg">
    <img alt="Hit rate and 95 percent interval for each historical forecaster and horizon; every interval crosses 50 percent or rests on too few independent calls" src="docs/img/dots-light.svg" width="100%">
  </picture>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/img/strip-dark.svg">
    <img alt="One dot per historical call showing net return at 4 hours, with the mean marked" src="docs/img/strip-light.svg" width="100%">
  </picture>
</p>

Full tables: [reports/LEADERBOARD.md](reports/LEADERBOARD.md). Every single call, with losses: [reports/calls.md](reports/calls.md).

## How the lock works

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/img/architecture-dark.svg">
    <img alt="Forecaster, adapter, lock, reveal, score and leaderboard in a row, with a verifier reading the lock and the reveal" src="docs/img/architecture-light.svg" width="100%">
  </picture>
</p>

1. **Call.** An adapter turns a forecaster's output into the JSON in [docs/CALL_FORMAT.md](docs/CALL_FORMAT.md). A random `nonce` is part of the call, so the hash cannot be guessed from "SOL short".
2. **Lock.** `ledger/commits.jsonl` gets one line: the hash, forecaster, horizon, mode and time, chained to the line before it. The file is committed and pushed straight away. Coin and direction are not in the line.
3. **Reveal.** After the horizon, the full call goes into `ledger/reveals.jsonl`. A call that is never revealed is **forfeit**: it counts as a miss at -1 R, so hiding bad calls costs the forecaster.
4. **Score.** Entry is the open of the first candle after `created_utc`. Exit is the open of the first candle one horizon later. Costs are 13 bps round trip (4.5 bps taker fee and 2 bps slippage per side). Funding is ignored.
5. **Verify.** `bta verify` recomputes every hash and the chain, checks that every earlier git version of both ledger files is a prefix of the current one, and flags any call that was locked more than 5 minutes after it was made.

A call only counts as **blind** if it was locked within 5 minutes of its own timestamp and first reached git within 15 minutes. Everything else is shown as `late` or `historical` and never enters a verdict. The full rules, written before any call was graded, are in [PREREGISTRATION.md](PREREGISTRATION.md).

## Quickstart

```bash
git clone https://github.com/PrafullJ0shi/blind-test-arena && cd blind-test-arena
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"

pytest -q                 # 15 tests
bta verify                # re-check every hash, the chain and the append-only rule
bta check-scores          # re-grade every graded call offline from data/candles/ and compare
bta score --offline       # rebuild reports/ from the cached candles, no network
python scripts/make_figures.py && python scripts/readme_stats.py && python scripts/build_site.py
```

To run the arena yourself (needs network, public endpoints only):

```bash
bta collect               # show what the adapters would lock now, change nothing
scripts/run_cycle.sh      # lock and push, reveal due calls, score, verify, push
```

Point the adapters at your own meter files with `BTA_HERD_METER` and `BTA_SENTIMENT_METER` (a path or a URL). Without them they read the author's local files, then the public repos on GitHub.

## Scheduled runner

- **On the author's machine:** `scripts/run_cycle.sh` once an hour, a few minutes after the meters refresh. It pushes the lock first and only then reveals and scores, so the lock reaches GitHub before any outcome exists. Pending calls live in `pending/` (not in git) until they are revealed. If that machine is lost, they are forfeit.
- **On GitHub:** [`ci/verify.yml`](ci/verify.yml) is a workflow that runs the tests, `bta verify` and `bta check-scores` on every push and every six hours, from a full clone. It only reads the repo. It is not switched on yet: copy it to `.github/workflows/` (the token used to publish this repo cannot push workflow files).

## Add a forecaster

Write calls in the [call format](docs/CALL_FORMAT.md) into `inbox/<forecaster>/` and add the name to `forecasters.json` with the `external` adapter (Crowd Crack and Copy-Lag Lab are already listed). Or add a module in `src/bta/adapters/` with `collect(cfg, name, now, coins, mids)`. A forecaster only calls when its own rule fires; silence is not a call.

## What this cannot show

- The time on a lock line is written by the machine that makes the call. Git history and the push to GitHub make an edit after the fact visible. The strongest check, the GitHub push event for each commit, is not automated here.
- Calls an hour apart on SOL and HYPE share one market. The independent count removes overlaps in time per coin, not the link between coins.
- Costs are a flat assumption, not measured fills. Funding and book depth are ignored.
- A first block of 30 independent calls that passes is a lead. A cell passes only if the next 30 pass too.

## Repo map

| Path | What it is |
| --- | --- |
| `ledger/` | `commits.jsonl` (the locks) and `reveals.jsonl`. Append only. |
| `data/candles/` | The public Hyperliquid candles every grade was computed from. |
| `reports/` | `leaderboard.json`, `LEADERBOARD.md`, `calls.md`. Written by `bta score`. |
| `src/bta/` | `core` (hash, ledger), `score`, `stats`, `verify`, `adapters/`. |
| `site/` | The static page, served at [prafullj0shi.github.io/blind-test-arena](https://prafullj0shi.github.io/blind-test-arena/). |
| `DESIGN.md`, `PREREGISTRATION.md` | The look and the rules, both written before the results. |
| `docs/hand/` | Handwritten margin notes, made with [Ductus](https://github.com/PrafullJ0shi/ductus). Only the finished images are here. |

MIT licence. Handwriting in the figures is rendered, not typed.
