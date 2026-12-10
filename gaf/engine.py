"""Monthly cross-sectional evaluation: rank, industry-neutralize, long-short, metrics."""
import numpy as np
import pandas as pd


def neutral_weights(signal: pd.Series, date: pd.Series, industry: pd.Series) -> pd.Series:
    """Rank to [-0.5, 0.5] within date, demean within industry, scale to unit gross per date."""
    frame = pd.DataFrame({"s": signal, "d": date, "i": industry}).dropna(subset=["s"])
    frame["r"] = frame.groupby("d")["s"].rank(pct=True) - 0.5
    frame["r"] -= frame.groupby(["d", "i"])["r"].transform("mean")
    gross = frame["r"].abs().groupby(frame["d"]).transform("sum")
    return (frame["r"] / gross.replace(0, np.nan)).reindex(signal.index)


def evaluate(panel: pd.DataFrame, signal: pd.Series, half_spread_bps: float = 10.0) -> pd.DataFrame:
    """Monthly long-short returns (gross and net), turnover and rank IC for one signal."""
    u = panel["in_universe"] & signal.notna() & panel["fwd_ret"].notna()
    p = panel.loc[u, ["permno", "date", "industry", "fwd_ret"]].copy()
    p["w"] = neutral_weights(signal[u], p["date"], p["industry"])
    p = p.dropna(subset=["w"])
    gross = (p["w"] * p["fwd_ret"]).groupby(p["date"]).sum()

    wide = p.pivot_table(index="date", columns="permno", values="w", fill_value=0.0)
    turnover = wide.diff().abs().sum(axis=1)
    turnover.iloc[0] = wide.iloc[0].abs().sum()
    cost = turnover * 2 * half_spread_bps * 1e-4

    ic = p.assign(s=signal[u]).groupby("date").apply(
        lambda x: x["s"].rank().corr(x["fwd_ret"].rank()), include_groups=False)
    out = pd.DataFrame({"gross": gross, "turnover": turnover, "ic": ic})
    out["net"] = out["gross"] - cost
    out.index = out.index + pd.offsets.MonthEnd(1)             # label by the month earned
    return out


def summarize(monthly: pd.DataFrame, col: str = "net") -> dict:
    r = monthly[col].dropna()
    n = len(r)
    sd = r.std(ddof=1)
    sr = r.mean() / sd * np.sqrt(12) if sd > 0 else np.nan
    return {
        "months": n,
        "ann_ret": r.mean() * 12,
        "ann_vol": sd * np.sqrt(12),
        "ir": sr,
        "t_stat": r.mean() / sd * np.sqrt(n) if sd > 0 else np.nan,
        "mean_ic": monthly["ic"].mean(),
        "turnover": monthly["turnover"].mean(),
        "skew": r.skew(),
        "kurt": r.kurt() + 3,
    }


def spanning_alpha(r: pd.Series, factors: pd.DataFrame) -> dict:
    """OLS alpha of a long-short return on benchmark factors (Newey-West, 6 lags)."""
    j = pd.concat([r.rename("y"), factors], axis=1, join="inner").dropna()
    y = j["y"].to_numpy()
    x = np.column_stack([np.ones(len(j)), j.drop(columns="y").to_numpy()])
    beta, *_ = np.linalg.lstsq(x, y, rcond=None)
    e = y - x @ beta
    xtx_inv = np.linalg.inv(x.T @ x)
    s = (x * e[:, None]).T @ (x * e[:, None])
    for lag in range(1, 7):
        w = 1 - lag / 7
        g = (x[lag:] * e[lag:, None]).T @ (x[:-lag] * e[:-lag, None])
        s += w * (g + g.T)
    cov = xtx_inv @ s @ xtx_inv
    return {"alpha_ann": beta[0] * 12, "alpha_t": beta[0] / np.sqrt(cov[0, 0]), "months": len(j)}
