# Call format

A call is one JSON object. Any forecaster can send one, in any language. Drop files in `inbox/<forecaster>/` (see `src/bta/adapters/external.py`) or call `bta.core.commit_calls`.

```json
{
  "forecaster": "crowd-crack",
  "coin": "SOL",
  "direction": "short",
  "horizon": "4h",
  "entry_ref": 66.9995,
  "created_utc": "2026-12-04T10:00:00Z",
  "rule_version": "v1",
  "strength": 41.2,
  "confidence": 0.58,
  "nonce": "0f3c...32 hex characters, random"
}
```

| Field | Needed | Meaning |
| --- | --- | --- |
| `forecaster` | yes | Name in `forecasters.json`. |
| `coin` | yes | Hyperliquid perp symbol, for example `SOL`. |
| `direction` | yes | `long` or `short`. There is no "flat" call. A forecaster with nothing to say sends nothing. |
| `horizon` | yes | `1h`, `4h` or `24h`. The call is marked to market at that time. No stops, no targets. |
| `entry_ref` | yes | The price the forecaster saw. For a sanity check only. The grade uses the next candle open. |
| `created_utc` | yes | When the forecaster made the call, `YYYY-MM-DDTHH:MM:SSZ`. Must be within 5 minutes of the lock. |
| `rule_version` | yes | Which version of the forecaster's rule produced it. |
| `nonce` | yes | Random string, at least 16 characters. It makes the hash impossible to guess before reveal. |
| `strength` | no | The forecaster's own size of signal, for later slicing. |
| `confidence` | no | Stated chance, 0.5 to 1.0, that the direction is right at the horizon. Used for calibration only. |

Extra fields are kept and hashed, and ignored by the grader.

The lock publishes only `sha256(canonical call)`, the forecaster, the horizon and a timestamp. Coin and direction stay hidden until the horizon has passed.
