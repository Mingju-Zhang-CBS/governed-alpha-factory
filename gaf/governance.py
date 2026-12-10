"""Research governance: every trial is recorded, and significance is judged against the count.

References
- Bailey & Lopez de Prado (2014), The Deflated Sharpe Ratio.
- Harvey, Liu & Zhu (2016), ...and the Cross-Section of Expected Returns (t > 3).
- Benjamini & Yekutieli (2001), FDR under dependence.
- Romano & Wolf (2005), Stepwise multiple testing as formalized data snooping.
"""
from datetime import datetime, timezone
import hashlib
import json
from math import erf, sqrt
from pathlib import Path

import numpy as np
import pandas as pd

EULER = 0.5772156649015329


def _phi(x):
    return 0.5 * (1 + erf(x / sqrt(2)))


def _phi_inv(p):
    # Bisection on the normal CDF; accurate to ~1e-12, avoids a SciPy dependency.
    lo, hi = -10.0, 10.0
    for _ in range(100):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if _phi(mid) < p else (lo, mid)
    return (lo + hi) / 2


class TrialLedger:
    """Append-only JSONL record of every evaluation, including failures and variants."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def record(self, factor: str, params: dict, period: str, stats: dict, note: str = "") -> str:
        spec = json.dumps({"factor": factor, "params": params}, sort_keys=True)
        row = {
            "trial_id": hashlib.sha256(f"{spec}|{period}".encode()).hexdigest()[:12],
            "recorded_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "factor": factor, "params": params, "period": period, "note": note,
            **{k: (None if pd.isna(v) else float(v)) for k, v in stats.items()},
        }
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row) + "\n")
        return row["trial_id"]

    def frame(self) -> pd.DataFrame:
        if not self.path.exists():
            return pd.DataFrame()
        return pd.read_json(self.path, lines=True)


def expected_max_sharpe(n_trials: int, sr_var: float) -> float:
    """E[max SR] across n independent null trials (per-period units)."""
    if n_trials <= 1:
        return 0.0
    return sqrt(sr_var) * ((1 - EULER) * _phi_inv(1 - 1 / n_trials)
                           + EULER * _phi_inv(1 - 1 / (n_trials * np.e)))


def deflated_sharpe(sr: float, n_obs: int, skew: float, kurt: float,
                    n_trials: int, sr_var: float) -> float:
    """Probability the true per-period Sharpe exceeds the best expected under N null trials."""
    sr0 = expected_max_sharpe(n_trials, sr_var)
    denom = sqrt(max(1e-12, 1 - skew * sr + (kurt - 1) / 4 * sr ** 2))
    return _phi((sr - sr0) * sqrt(n_obs - 1) / denom)


def by_fdr(pvalues: pd.Series, alpha: float) -> pd.Series:
    """Benjamini-Yekutieli rejections (valid under arbitrary dependence)."""
    p = pvalues.sort_values()
    m = len(p)
    c = sum(1 / i for i in range(1, m + 1))
    thresh = alpha * np.arange(1, m + 1) / (m * c)
    passed = p.to_numpy() <= thresh
    k = passed.nonzero()[0].max() + 1 if passed.any() else 0
    out = pd.Series(False, index=p.index)
    out.iloc[:k] = True
    return out.reindex(pvalues.index)


def romano_wolf(returns: pd.DataFrame, draws: int = 2000, block: int = 6,
                seed: int = 0) -> pd.Series:
    """Step-down adjusted p-values for H0: mean <= 0, using a circular block bootstrap."""
    r = returns.dropna(how="any")
    x = r.to_numpy()
    n, k = x.shape
    t_obs = x.mean(0) / (x.std(0, ddof=1) / np.sqrt(n))
    centered = x - x.mean(0)
    rng = np.random.default_rng(seed)
    n_blocks = int(np.ceil(n / block))
    t_boot = np.empty((draws, k))
    for b in range(draws):
        starts = rng.integers(0, n, n_blocks)
        idx = ((starts[:, None] + np.arange(block)) % n).ravel()[:n]
        s = centered[idx]
        t_boot[b] = s.mean(0) / (s.std(0, ddof=1) / np.sqrt(n))
    order = np.argsort(-t_obs)
    adj = np.empty(k)
    for j, col in enumerate(order):
        remaining = order[j:]
        max_t = t_boot[:, remaining].max(axis=1)
        adj[col] = (max_t >= t_obs[col]).mean()
    adj_sorted = np.maximum.accumulate(adj[order])          # enforce monotonicity
    adj[order] = adj_sorted
    return pd.Series(adj, index=r.columns)


def verdict(stats: pd.DataFrame, rw_p: pd.Series, n_trials: int, cfg: dict) -> pd.DataFrame:
    """Combine naive, HLZ, FDR, Romano-Wolf and DSR judgments for each factor."""
    out = stats.copy()
    out["naive_pass"] = out["t_stat"] > 1.96
    out["hlz_pass"] = out["t_stat"] > cfg["hlz_t_threshold"]
    pvals = pd.Series([1 - _phi(t) for t in out["t_stat"]], index=out.index)
    out["by_fdr_pass"] = by_fdr(pvals, cfg["fdr_alpha"])
    out["rw_p"] = rw_p.reindex(out.index)
    sr_m = out["ir"] / np.sqrt(12)
    # Variance of SR estimates under the null (sampling variance 1/T). The cross-trial variance
    # in Bailey & Lopez de Prado is inflated here by genuine effects and sign-flipped signals.
    var = 1.0 / float(out["months"].median())
    out["dsr"] = [deflated_sharpe(s, int(n), sk, ku, n_trials, var)
                  for s, n, sk, ku in zip(sr_m, out["months"], out["skew"], out["kurt"])]
    return out
