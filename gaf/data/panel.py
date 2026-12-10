"""Point-in-time monthly panel: CRSP returns + lagged Compustat + I/B/E/S.

Every column on row (permno, date) is information available at the close of `date`.
`fwd_ret` is the only forward-looking column; it is the return over the next month and is
used exclusively as the evaluation target.
"""
import numpy as np
import pandas as pd


def _month_end(s):
    return (pd.to_datetime(s) + pd.offsets.MonthEnd(0)).astype("datetime64[ns]")


def crsp_returns(msf: pd.DataFrame, delist: pd.DataFrame | None = None) -> pd.DataFrame:
    """Monthly returns with delisting returns folded in (Shumway 1997 for missing performance delists)."""
    df = msf.copy()
    df["date"] = _month_end(df["date"])
    if delist is None and "dlstcd" in df.columns:          # web-query extract carries delisting inline
        delist = df.loc[df["dlstcd"].notna(), ["permno", "date", "dlret", "dlstcd"]].rename(columns={"date": "dlstdt"})
        df = df.drop(columns=["dlret", "dlstcd"])
    if delist is not None and len(delist):
        d = delist.copy()
        d["date"] = _month_end(d["dlstdt"])
        perf = d["dlstcd"].between(500, 599)
        d["dlret"] = d["dlret"].where(d["dlret"].notna() | ~perf, -0.30)
        df = df.merge(d[["permno", "date", "dlret"]], on=["permno", "date"], how="left")
        r, dl = df["ret"], df["dlret"]
        df["ret"] = np.where(dl.notna(), (1 + r.fillna(0)) * (1 + dl) - 1, r)
        df = df.drop(columns="dlret")
    df["prc"] = df["prc"].abs()
    df["mktcap"] = df["prc"] * df["shrout"]                     # $000s
    df["adj_shrout"] = df["shrout"] * df["cfacshr"].fillna(1.0)
    df = df.sort_values(["permno", "date"]).drop_duplicates(["permno", "date"], keep="last")
    nxt = df.groupby("permno")["date"].shift(-1)
    consecutive = nxt == df["date"] + pd.offsets.MonthEnd(1)
    df["fwd_ret"] = df.groupby("permno")["ret"].shift(-1).where(consecutive)
    return df.reset_index(drop=True)


def universe(df: pd.DataFrame, min_price: float, top_n: int) -> pd.Series:
    """Investable flag at each formation date, using only that date's price and size."""
    ok = df["prc"].ge(min_price) & df["mktcap"].gt(0) & df["ret"].notna()
    rank = df["mktcap"].where(ok).groupby(df["date"]).rank(ascending=False, method="first")
    return ok & rank.le(top_n)


def attach_compustat(df: pd.DataFrame, funda: pd.DataFrame, link: pd.DataFrame,
                     lag_months: int = 6) -> pd.DataFrame:
    """Annual fundamentals become visible `lag_months` after fiscal year end, then carry forward."""
    f = funda.copy()
    f["datadate"] = pd.to_datetime(f["datadate"])
    f = f.sort_values(["gvkey", "datadate"])
    g = f.groupby("gvkey")
    f["at_lag"] = g["at"].shift(1)
    f["visible"] = (_month_end(f["datadate"]) + pd.offsets.MonthEnd(lag_months)).astype("datetime64[ns]")

    lk = link.copy()
    lk["linkdt"] = pd.to_datetime(lk["linkdt"])
    lk["linkenddt"] = pd.to_datetime(lk["linkenddt"]).fillna(pd.Timestamp("2099-12-31"))
    f = f.merge(lk[["gvkey", "permno", "linkdt", "linkenddt"]], on="gvkey", how="inner")
    f = f[(f["datadate"] >= f["linkdt"]) & (f["datadate"] <= f["linkenddt"])]
    f = f.sort_values("visible").drop_duplicates(["permno", "visible"], keep="last")

    f["permno"] = f["permno"].astype("int64")
    df = df.assign(permno=df["permno"].astype("int64"))
    cols = ["at", "at_lag", "ceq", "revt", "cogs", "ib", "oancf", "datadate"]
    out = pd.merge_asof(
        df.sort_values("date"), f[["permno", "visible", *cols]].sort_values("visible"),
        left_on="date", right_on="visible", by="permno", direction="backward",
        tolerance=pd.Timedelta(days=550))                       # stale after ~18 months
    return out.drop(columns="visible").sort_values(["permno", "date"]).reset_index(drop=True)


def attach_ibes(df: pd.DataFrame, statsum: pd.DataFrame, link: pd.DataFrame) -> pd.DataFrame:
    """Consensus FY1 EPS as of each statistics period, mapped to PERMNO by date-valid link."""
    s = statsum.copy()
    s["date"] = _month_end(s["statpers"])
    lk = link.copy()
    lk["sdate"], lk["edate"] = pd.to_datetime(lk["sdate"]), pd.to_datetime(lk["edate"])
    s = s.merge(lk[["ticker", "permno", "sdate", "edate"]], on="ticker", how="inner")
    s = s[(s["statpers"].pipe(pd.to_datetime) >= s["sdate"]) & (pd.to_datetime(s["statpers"]) <= s["edate"])]
    s = s.sort_values("statpers").drop_duplicates(["permno", "date"], keep="last")
    s["permno"] = s["permno"].astype("int64")
    df = df.assign(permno=df["permno"].astype("int64"))
    return df.merge(s[["permno", "date", "meanest", "stdev", "numest"]], on=["permno", "date"], how="left")


def build_panel(frames: dict, study) -> pd.DataFrame:
    s = study["sample"]
    df = crsp_returns(frames["crsp_msf"], frames.get("crsp_msedelist"))
    if "comp_funda" in frames:
        df = attach_compustat(df, frames["comp_funda"], frames["ccm_link"],
                              study["visibility"]["compustat_annual_lag_months"])
    if "ibes_statsum" in frames:
        df = attach_ibes(df, frames["ibes_statsum"], frames["ibes_crsp_link"])
    df["in_universe"] = universe(df, s["min_price"], s["top_n_by_mktcap"])
    df["industry"] = (df["siccd"].fillna(9999) // 100).astype(int)
    return df
