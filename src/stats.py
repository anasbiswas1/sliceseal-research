"""Exact intervals, AUC and the paired bootstrap used by the gates and the main results (plan v2, Section 9)."""
from __future__ import annotations

import math

import numpy as np
from scipy import stats as st


def cp_interval(x: int, n: int, conf: float = 0.95):
    """Two-sided exact (Clopper-Pearson) interval for a binomial rate."""
    if n == 0:
        return (float("nan"), float("nan"))
    a = 1 - conf
    lo = 0.0 if x == 0 else float(st.beta.ppf(a / 2, x, n - x + 1))
    hi = 1.0 if x == n else float(st.beta.ppf(1 - a / 2, x + 1, n - x))
    return (lo, hi)


def zero_failure_upper_bound(n: int, conf: float = 0.95) -> float:
    """One-sided exact upper limit on a rate when 0 failures are seen in n independent trials (a bound, never a rate)."""
    if n <= 0:
        return 1.0
    return float(1 - (1 - conf) ** (1.0 / n))


def auc(pos, neg) -> float:
    """Probability that a random positive scores above a random negative (ties count one half)."""
    pos, neg = list(pos), list(neg)
    if not pos or not neg:
        return float("nan")
    wins = 0.0
    for p in pos:
        for q in neg:
            wins += 1.0 if p > q else 0.5 if p == q else 0.0
    return wins / (len(pos) * len(neg))


def paired_bootstrap_diff(a, b, reps: int = 2000, conf: float = 0.95, seed: int = 0, strata=None):
    """Mean of a - b with a bootstrap interval; resampling by unit, within strata when given."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    assert a.shape == b.shape
    d = a - b
    rng = np.random.default_rng(seed)
    groups = [np.arange(len(d))] if strata is None else [np.flatnonzero(np.asarray(strata) == s) for s in sorted(set(strata))]
    means = []
    for _ in range(reps):
        idx = np.concatenate([rng.choice(g, size=len(g), replace=True) for g in groups])
        means.append(d[idx].mean())
    lo, hi = np.quantile(means, [(1 - conf) / 2, 1 - (1 - conf) / 2])
    return float(d.mean()), float(lo), float(hi)


def wilson(x: int, n: int, conf: float = 0.95):
    if n == 0:
        return (float("nan"), float("nan"))
    z = st.norm.ppf(1 - (1 - conf) / 2)
    p = x / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (max(0.0, centre - half), min(1.0, centre + half))
