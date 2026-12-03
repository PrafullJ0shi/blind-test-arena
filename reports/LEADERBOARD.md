# Leaderboard

Scoring `v1`. Costs 13 bps round trip. Written by `bta score`; do not edit by hand.

Calls on the ledger: 1155. Graded 976, horizon not reached yet 179, waiting for candle data 0, forfeit 0.

## Blind calls

Locked before the outcome existed. This is the table that counts.

| Forecaster | Horizon | n | n indep | Wins | Losses | Forfeit | Hit rate (95% CI) | Mean net | Mean R | p binom | p perm | Verdict |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | --- |
| herd | 1h | 0 | 0 | 0 | 0 | 0 | - | - | - | - | - | not distinguishable from chance: only 0 independent calls so far (30 needed) |
| herd | 24h | 0 | 0 | 0 | 0 | 0 | - | - | - | - | - | not distinguishable from chance: only 0 independent calls so far (30 needed) |
| herd | 4h | 0 | 0 | 0 | 0 | 0 | - | - | - | - | - | not distinguishable from chance: only 0 independent calls so far (30 needed) |
| sentiment-meter-lean | 1h | 0 | 0 | 0 | 0 | 0 | - | - | - | - | - | not distinguishable from chance: only 0 independent calls so far (30 needed) |
| sentiment-meter-lean | 24h | 0 | 0 | 0 | 0 | 0 | - | - | - | - | - | not distinguishable from chance: only 0 independent calls so far (30 needed) |
| sentiment-meter-lean | 4h | 0 | 0 | 0 | 0 | 0 | - | - | - | - | - | not distinguishable from chance: only 0 independent calls so far (30 needed) |

Multiple testing: 0 blind cell(s) have 30 independent calls, so the p threshold is 0.0500.

## Historical calls (not blind)

Herd's older logged signals, imported after their outcomes existed. They show how the grading behaves on real signals. They do not count toward any verdict.

| Forecaster | Horizon | n | n indep | Wins | Losses | Forfeit | Hit rate (95% CI) | Mean net | Mean R | p binom | p perm | Verdict |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | --- |
| herd:entry_copy | 1h | 26 | 23 | 16 | 10 | 0 | 62% (43% to 78%) | +0.29% | +0.58 | 0.405 | 0.048 | not distinguishable from chance: only 23 independent calls so far (30 needed) |
| herd:entry_copy | 24h | 20 | 5 | 11 | 9 | 0 | 55% (34% to 74%) | +0.56% | +0.22 | 1.000 | 0.375 | not distinguishable from chance: only 5 independent calls so far (30 needed) |
| herd:entry_copy | 4h | 25 | 16 | 10 | 15 | 0 | 40% (23% to 59%) | +0.21% | +0.21 | 0.804 | 0.683 | not distinguishable from chance: only 16 independent calls so far (30 needed) |
| herd:fresh_entry | 1h | 334 | 96 | 158 | 176 | 0 | 47% (42% to 53%) | -0.05% | -0.11 | 0.082 | 0.619 | not distinguishable from chance |
| herd:fresh_entry | 24h | 225 | 8 | 132 | 93 | 0 | 59% (52% to 65%) | +0.99% | +0.40 | 1.000 | 0.977 | not distinguishable from chance: only 8 independent calls so far (30 needed) |
| herd:fresh_entry | 4h | 294 | 35 | 146 | 148 | 0 | 50% (44% to 55%) | +0.08% | +0.08 | 0.311 | 0.470 | not distinguishable from chance |
| herd:live_call | 1h | 12 | 12 | 5 | 7 | 0 | 42% (19% to 68%) | +0.15% | +0.30 | 0.774 | 0.479 | not distinguishable from chance: only 12 independent calls so far (30 needed) |
| herd:live_call | 24h | 8 | 4 | 6 | 2 | 0 | 75% (41% to 93%) | -0.53% | -0.21 | 0.625 | 0.875 | not distinguishable from chance: only 4 independent calls so far (30 needed) |
| herd:live_call | 4h | 11 | 11 | 6 | 5 | 0 | 55% (28% to 79%) | +0.20% | +0.20 | 1.000 | 0.694 | not distinguishable from chance: only 11 independent calls so far (30 needed) |
| herd:persistent_lean | 1h | 8 | 8 | 3 | 5 | 0 | 38% (14% to 69%) | +0.02% | +0.05 | 0.727 | 0.617 | not distinguishable from chance: only 8 independent calls so far (30 needed) |
| herd:persistent_lean | 24h | 6 | 2 | 3 | 3 | 0 | 50% (19% to 81%) | -0.96% | -0.38 | 0.500 | 0.500 | not distinguishable from chance: only 2 independent calls so far (30 needed) |
| herd:persistent_lean | 4h | 7 | 5 | 3 | 4 | 0 | 43% (16% to 75%) | -0.62% | -0.62 | 1.000 | 0.875 | not distinguishable from chance: only 5 independent calls so far (30 needed) |

## Calibration

**historical:herd:live_call**, n 31, Brier 0.242 against 0.25 for a coin flip

| Stated | n | Observed |
| --- | ---: | ---: |
| 0.5-0.6 (mean 0.51) | 31 | 0.58 |

