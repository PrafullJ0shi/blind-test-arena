"""Small, dependency free tests: Wilson interval, exact binomial, sign-flip permutation, calibration."""
from __future__ import annotations

import math
import random
from itertools import product


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def binom_two_sided(k: int, n: int, p0: float = 0.5) -> float:
    """Exact two sided binomial p value (sum of outcomes no more likely than the observed one)."""
    if n == 0:
        return 1.0
    pmf = [math.comb(n, i) * p0 ** i * (1 - p0) ** (n - i) for i in range(n + 1)]
    obs = pmf[k]
    return min(1.0, sum(x for x in pmf if x <= obs * (1 + 1e-9)))


def signflip_p(gross: list[float], cost: float, observed_mean_net: float, draws: int = 20000, seed: int = 20261204) -> float:
    """Two sided p for the mean net return against randomly flipped directions.

    `gross` holds the unsigned price moves in the called direction (signed, as realised). Under the
    null each call's direction is a coin flip, so its gross return is +g or -g. Costs stay fixed.
    """
    n = len(gross)
    if n == 0:
        return 1.0
    a = [abs(g) for g in gross]
    if n <= 16:
        means = [sum((s * x) for s, x in zip(signs, a)) / n - cost for signs in product((1, -1), repeat=n)]
    else:
        rng = random.Random(seed)
        means = []
        for _ in range(draws):
            means.append(sum(x if rng.random() < 0.5 else -x for x in a) / n - cost)
    eps = 1e-12
    hi = sum(1 for m in means if m >= observed_mean_net - eps) / len(means)
    lo = sum(1 for m in means if m <= observed_mean_net + eps) / len(means)
    return min(1.0, 2 * min(hi, lo))


def calibration(pairs: list[tuple[float, bool]], bins=(0.5, 0.6, 0.7, 0.8, 0.9, 1.0001)) -> dict:
    """pairs of (stated confidence, call was right). Returns bin table and Brier score."""
    rows = []
    for lo, hi in zip(bins[:-1], bins[1:]):
        sel = [(c, w) for c, w in pairs if lo <= c < hi]
        if sel:
            rows.append({"bin": f"{lo:.1f}-{min(hi, 1.0):.1f}", "n": len(sel),
                         "stated": sum(c for c, _ in sel) / len(sel), "observed": sum(1 for _, w in sel if w) / len(sel)})
    brier = sum((c - (1.0 if w else 0.0)) ** 2 for c, w in pairs) / len(pairs) if pairs else None
    return {"n": len(pairs), "bins": rows, "brier": brier, "brier_coin_flip": 0.25}
