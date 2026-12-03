# Preregistration

Written before any call was graded. Version `v1`, 2026-12-04. The rules below are implemented in `src/bta/` and changed only by a new version (`v2`), which is a new file next to this one. Old calls keep the version they were committed under.

## Question

Do the forecasters in this research sprint call the direction of a Hyperliquid perpetual better than a random direction, after fees and slippage, on calls that were locked before the outcome existed?

Forecasters: Herd of Top Traders meter (`herd`), the sentiment meter (`sentiment-meter`, `sentiment-meter-lean`), Crowd Crack (`crowd-crack`) and Copy-Lag Lab (`copy-lag-lab`). The last two have no adapter output yet, so they have no calls and no row in the table until they send some.

## What a call is

```
forecaster, coin, direction (long or short), horizon (1h, 4h or 24h),
entry_ref (a price, for sanity only), created_utc, rule_version, strength (optional),
confidence (optional, the stated chance the direction is right at the horizon), nonce
```

A forecaster only calls when its own rule fires. Silence is not a call and is not graded. Rules are declared in `forecasters.json` and are:

| Forecaster | Fires when | Direction |
| --- | --- | --- |
| `herd` | Herd meter for the coin is at +30 or above, or at -30 or below (its own BUY and SELL thresholds) | sign of the meter |
| `sentiment-meter` | sentiment meter at +30 or above, or -30 or below (its own bullish and bearish labels) | sign of the meter |
| `sentiment-meter-lean` | sentiment meter at +10 or above, or -10 or below | sign of the meter |

Each firing writes one call per horizon (1h, 4h, 24h). While a call from the same forecaster, coin and horizon is still inside its horizon, no new call is written for it, so open calls do not pile up on top of each other.

## Lock

1. The call, with a random 128 bit `nonce`, is serialised as canonical JSON (sorted keys, no spaces) and hashed with SHA-256.
2. Only the hash, the forecaster, the horizon, the mode and `committed_utc` go into `ledger/commits.jsonl`, chained to the previous line (`chain = sha256(prev_chain + hash + committed_utc + forecaster + horizon)`). That file is committed and pushed.
3. After the horizon has passed, the full call is appended to `ledger/reveals.jsonl`. The verifier recomputes the hash.
4. A call is **blind** only if `created_utc <= committed_utc <= created_utc + 300 s`, and the git commit that first held its line in `commits.jsonl` is dated no later than `created_utc + 900 s`. Anything later is listed as `late` and is not counted in blind results.
5. A committed call that is not revealed within 24 hours after its horizon ends is **forfeit**. It is counted as a miss with a loss of 1 R. Cherry picking by not revealing therefore costs the forecaster.
6. Both ledger files are append only. The verifier checks that every earlier git version of each file is a prefix of the current one.

`mode` is `blind` or `historical`. Historical calls are Herd's older logged signals, imported after the fact, and **never** count in a blind result, in the multiple-testing count or in any verdict.

## Grading (`scoring v1`)

- Candles: public Hyperliquid `candleSnapshot`. The `1m` interval when it still covers the time, then `5m`, then `15m`. The interval used is stored with the grade.
- Entry: the open of the first candle that starts at or after `created_utc`. Exit: the open of the first candle that starts at or after entry time plus the horizon.
- Gross return: `direction * (exit / entry - 1)`.
- Costs: taker fee 4.5 bps per side and slippage 2 bps per side, so 13 bps round trip. Funding is ignored (stated as a limit).
- Net return: gross return minus 13 bps.
- Win: net return above 0.
- R: net return divided by a fixed risk unit by horizon: 0.5% for 1h, 1.0% for 4h, 2.5% for 24h. This is a unit, not a stop. Calls are marked to the horizon, there are no stops or targets.
- A call whose `entry_ref` differs from the entry candle open by more than 100 bps is still graded on the candle and flagged `ref_mismatch`.
- A call whose candles cannot be fetched is `pending` and stays on the ledger.

## Statistics (per scope, forecaster and horizon cell)

- `n` is every graded call. `n_indep` is the largest set of calls in the cell, per coin, whose start times are at least one horizon apart (greedy by time). All tests use only the independent calls.
- Hit rate with a 95% Wilson interval.
- Exact two sided binomial test of wins against 0.5.
- Sign-flip permutation test on mean net return: the direction of each independent call is flipped at random with its costs fixed, 20,000 draws, seed 20261204 (exact enumeration when `n_indep` is 16 or less). The p value is two sided.
- Multiple testing: `alpha = 0.05 / m`, where `m` is the number of blind cells with `n_indep` at least 30 (and at least 1).
- Calibration: for calls with a `confidence`, five bins 0.5 to 1.0; stated against observed hit rate, plus the Brier score against the 0.25 of a coin flip. Shown only with at least 30 calls with a confidence.

## Verdict labels

1. `n_indep` under 30: **not distinguishable from chance, only n independent calls so far (30 needed)**.
2. Binomial p and permutation p both under `alpha` and hit rate over 0.5 and mean net R over 0: **distinguishable from chance, positive after costs (first block, not yet repeated)**.
3. Both p under `alpha` and hit rate under 0.5: **distinguishable from chance, worse than a random direction**.
4. Otherwise: **not distinguishable from chance**.

## What counts as a pass

A forecaster-horizon cell passes only if verdict 2 holds on its first 30 independent blind calls **and** again on the next 30. One block is a lead, not a result. Nothing in this repo claims a pass yet.

## Limits stated now

- The timestamp on a commit line is written by the box that makes the call. The check against the git commit date and the push to GitHub make an after the fact edit visible, but the git date is also set by the author. A third party timestamp (the GitHub push event for the commit) is the strongest evidence and is not checked by the verifier.
- Calls in the same hour on correlated coins are not independent. Counting per coin does not remove that.
- Costs are a flat assumption, not measured fills. Funding and order book depth are ignored.
- Many calls in a short time share one market regime.
- Pending call contents are kept on one machine until reveal (`pending/`, not in git). If that machine is lost, those calls are forfeit.
