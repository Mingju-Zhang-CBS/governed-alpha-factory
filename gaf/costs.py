"""Stock-level half-spreads from WRDS Intraday Indicators (docs/PREREGISTRATION_COSTS.md)."""
import numpy as np
import pandas as pd

FIT_START, FIT_END = "2003-01-31", "2005-12-31"
PRE_IID = pd.Timestamp("2003-01-01")


def _features(df: pd.DataFrame) -> pd.DataFrame:
    turn = (df["vol"] / df["shrout"]).replace([np.inf, 0], np.nan)
    turn12 = turn.groupby(df["permno"], sort=False).transform(lambda x: x.rolling(12, min_periods=6).mean())
    return pd.DataFrame({"const": 1.0, "lmcap": np.log(df["mktcap"]), "lprc": np.log(df["prc"]),
                         "lturn": np.log(turn12)}, index=df.index)


def attach(panel: pd.DataFrame, iid: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Adds hs_measured (decimal half-spread), hs_flag (measured/imputed), hs_cost and hs_cost_x2pre."""
    s = iid.copy()
    s["date"] = (pd.to_datetime(s["month"]) + pd.offsets.MonthEnd(0)).astype("datetime64[ns]")
    # WRDS IID "percent" effective spread is stored as a decimal fraction (median stock-month 0.0018,
    # i.e. 18 bp); half of it is the cost of one traded dollar.
    s["hs"] = s["es_pct_median"] / 2
    s = s.sort_values("days").drop_duplicates(["permno", "date"], keep="last")
    s["permno"] = s["permno"].astype("int64")
    df = panel.merge(s[["permno", "date", "hs"]], on=["permno", "date"], how="left")

    x = _features(df)
    fit = df["date"].between(FIT_START, FIT_END) & df["in_universe"] & df["hs"].gt(0) & x.notna().all(axis=1)
    beta, *_ = np.linalg.lstsq(x[fit].to_numpy(), np.log(df.loc[fit, "hs"]).to_numpy(), rcond=None)
    pred = np.exp(x.to_numpy() @ beta)
    measured = df["hs"].gt(0)
    df["hs_flag"] = np.where(measured, "measured", "imputed")
    df["hs_cost"] = np.clip(np.where(measured, df["hs"], pred), 0.5e-4, 0.05)
    pre = (~measured) & (df["date"] < PRE_IID)
    df["hs_cost_x2pre"] = np.where(pre, df["hs_cost"] * 2, df["hs_cost"])
    u = df["in_universe"]
    info = {"fit_coefficients": dict(zip(x.columns, map(float, beta))),
            "fit_rows": int(fit.sum()),
            "measured_share_in_universe_2003plus": float(measured[u & (df["date"] >= PRE_IID)].mean()),
            "median_half_spread_bps_by_year": (df[u].groupby(df.loc[u, "date"].dt.year)["hs_cost"].median() * 1e4)
            .round(2).to_dict()}
    return df.drop(columns="hs"), info
