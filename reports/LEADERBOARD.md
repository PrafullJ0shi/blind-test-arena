# Leaderboard

Scoring `v1`. Costs 13 bps round trip. Written by `bta score`; do not edit by hand.

Calls on the ledger: 1155. Graded 1060, horizon not reached yet 95, waiting for candle data 0, forfeit 0.

## Blind calls

Locked before the outcome existed. This is the table that counts.

| Forecaster | Horizon | n | n indep | Wins | Losses | Forfeit | Hit rate (95% CI) | Mean net | Mean R | p binom | p perm | Verdict |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | --- |
| herd | 1h | 1 | 1 | 0 | 1 | 0 | 0% (0% to 79%) | -1.55% | -3.10 | 1.000 | 1.000 | not distinguishable from chance: only 1 independent calls so far (30 needed) |
| herd | 4h | 1 | 1 | 0 | 1 | 0 | 0% (0% to 79%) | -3.51% | -3.51 | 1.000 | 1.000 | not distinguishable from chance: only 1 independent calls so far (30 needed) |
| sentiment-meter-lean | 1h | 2 | 2 | 1 | 1 | 0 | 50% (9% to 91%) | -0.26% | -0.52 | 1.000 | 1.000 | not distinguishable from chance: only 2 independent calls so far (30 needed) |
| sentiment-meter-lean | 4h | 2 | 2 | 0 | 2 | 0 | 0% (0% to 66%) | -2.32% | -2.32 | 0.500 | 0.500 | not distinguishable from chance: only 2 independent calls so far (30 needed) |

Multiple testing: 0 blind cell(s) have 30 independent calls, so the p threshold is 0.0500.

## Historical calls (not blind)

Herd's older logged signals, imported after their outcomes existed. They show how the grading behaves on real signals. They do not count toward any verdict.

| Forecaster | Horizon | n | n indep | Wins | Losses | Forfeit | Hit rate (95% CI) | Mean net | Mean R | p binom | p perm | Verdict |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | --- |
| herd:entry_copy | 1h | 27 | 24 | 17 | 10 | 0 | 63% (44% to 78%) | +0.33% | +0.66 | 0.307 | 0.025 | not distinguishable from chance: only 24 independent calls so far (30 needed) |
| herd:entry_copy | 24h | 23 | 6 | 13 | 10 | 0 | 57% (37% to 74%) | +0.25% | +0.10 | 0.688 | 0.281 | not distinguishable from chance: only 6 independent calls so far (30 needed) |
| herd:entry_copy | 4h | 27 | 17 | 10 | 17 | 0 | 37% (22% to 56%) | +0.03% | +0.03 | 0.629 | 0.682 | not distinguishable from chance: only 17 independent calls so far (30 needed) |
| herd:fresh_entry | 1h | 335 | 96 | 159 | 176 | 0 | 47% (42% to 53%) | -0.05% | -0.10 | 0.082 | 0.619 | not distinguishable from chance |
| herd:fresh_entry | 24h | 252 | 8 | 144 | 108 | 0 | 57% (51% to 63%) | +0.78% | +0.31 | 1.000 | 0.977 | not distinguishable from chance: only 8 independent calls so far (30 needed) |
| herd:fresh_entry | 4h | 335 | 37 | 166 | 169 | 0 | 50% (44% to 55%) | +0.03% | +0.03 | 0.188 | 0.226 | not distinguishable from chance |
| herd:live_call | 1h | 12 | 12 | 5 | 7 | 0 | 42% (19% to 68%) | +0.15% | +0.30 | 0.774 | 0.479 | not distinguishable from chance: only 12 independent calls so far (30 needed) |
| herd:live_call | 24h | 9 | 5 | 6 | 3 | 0 | 67% (35% to 88%) | -0.70% | -0.28 | 1.000 | 1.000 | not distinguishable from chance: only 5 independent calls so far (30 needed) |
| herd:live_call | 4h | 12 | 12 | 6 | 6 | 0 | 50% (25% to 75%) | -0.10% | -0.10 | 1.000 | 0.974 | not distinguishable from chance: only 12 independent calls so far (30 needed) |
| herd:persistent_lean | 1h | 8 | 8 | 3 | 5 | 0 | 38% (14% to 69%) | +0.02% | +0.05 | 0.727 | 0.617 | not distinguishable from chance: only 8 independent calls so far (30 needed) |
| herd:persistent_lean | 24h | 6 | 2 | 3 | 3 | 0 | 50% (19% to 81%) | -0.96% | -0.38 | 0.500 | 0.500 | not distinguishable from chance: only 2 independent calls so far (30 needed) |
| herd:persistent_lean | 4h | 8 | 6 | 3 | 5 | 0 | 38% (14% to 69%) | -0.87% | -0.87 | 1.000 | 0.438 | not distinguishable from chance: only 6 independent calls so far (30 needed) |

## Calibration

**historical:herd:live_call**, n 33, Brier 0.243 against 0.25 for a coin flip

| Stated | n | Observed |
| --- | ---: | ---: |
| 0.5-0.6 (mean 0.51) | 33 | 0.55 |

