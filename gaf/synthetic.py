"""Synthetic CRSP/Compustat-shaped inputs with two planted effects and many null ones.

Planted: (1) persistent drift in expected returns -> 12-1 momentum works;
         (2) latent quality revealed in gross profit -> gross profitability works.
Everything else (book equity, accruals, issuance, analyst fields) is unrelated noise,
so a governance layer should admit at most those two.
"""
import numpy as np
import pandas as pd


def make_inputs(n_firms: int = 600, start: str = "1997-01-31", end: str = "2024-12-31",
                seed: int = 7, options: bool = False) -> dict:
    rng = np.random.default_rng(seed)
    dates = pd.date_range(start, end, freq="ME")
    t, n = len(dates), n_firms
    quality = rng.standard_normal(n)
    drift = np.zeros((t, n))
    for k in range(1, t):
        drift[k] = 0.92 * drift[k - 1] + 0.004 * rng.standard_normal(n)
    mkt = 0.006 + 0.045 * rng.standard_normal(t)
    beta = 0.7 + 0.6 * rng.random(n)
    eps = 0.09 * rng.standard_normal((t, n))
    ret = np.clip(beta * mkt[:, None] + drift + 0.0025 * quality + eps, -0.95, None)

    price = 20 * np.exp(np.cumsum(np.log1p(ret), axis=0)) * np.exp(rng.normal(0, 1, n))
    shrout = np.exp(rng.normal(10, 1.2, n)) * np.exp(np.cumsum(0.002 * rng.standard_normal((t, n)), 0))
    vol = shrout * np.exp(rng.normal(-1.5, 0.5, (t, n)))
    sic = rng.choice([2000, 2800, 3500, 3600, 4900, 6000, 7300, 8000], n)

    msf = pd.DataFrame({
        "permno": np.tile(np.arange(10001, 10001 + n), t),
        "date": np.repeat(dates, n),
        "ret": ret.ravel(), "retx": ret.ravel(), "prc": price.ravel(),
        "shrout": shrout.ravel(), "vol": vol.ravel(), "cfacshr": 1.0,
        "shrcd": 10, "exchcd": 1, "siccd": np.tile(sic, t),
    })

    years = range(dates[0].year, dates[-1].year + 1)
    rows = []
    at = np.exp(rng.normal(7, 1.5, n))
    for y in years:
        at = at * np.exp(0.05 + 0.1 * rng.standard_normal(n))
        revt = at * np.exp(rng.normal(-0.2, 0.3, n))
        gp = 0.30 + 0.12 * quality + 0.06 * rng.standard_normal(n)
        ib = at * 0.05 * rng.standard_normal(n)
        rows.append(pd.DataFrame({
            "gvkey": [f"{i:06d}" for i in range(n)], "datadate": pd.Timestamp(f"{y}-12-31"),
            "fyear": y, "at": at, "ceq": at * rng.uniform(0.2, 0.6, n), "revt": revt,
            "cogs": revt - gp * at, "ib": ib, "oancf": ib + at * 0.03 * rng.standard_normal(n),
            "txditc": 0.0, "pstkrv": 0.0,
        }))
    funda = pd.concat(rows, ignore_index=True)
    link = pd.DataFrame({"gvkey": [f"{i:06d}" for i in range(n)],
                         "permno": np.arange(10001, 10001 + n), "linktype": "LC", "linkprim": "P",
                         "linkdt": pd.Timestamp("1990-01-01"), "linkenddt": pd.NaT})
    out = {"crsp_msf": msf, "comp_funda": funda, "ccm_link": link}
    if options:
        out.update(_options(rng, dates, drift, n))
    return out


def _options(rng, dates, drift, n):
    """Implied vols whose call-put spread partly reveals the persistent drift (informed trading);
    skew and IV-RV are noise. Every value at t depends only on information at t."""
    t = len(dates)
    base = 0.35 + 0.1 * rng.random(n)
    rv = base * np.exp(0.15 * rng.standard_normal((t, n)))
    spread = 1.5 * drift + 0.01 * rng.standard_normal((t, n))
    c50 = base + 0.03 * rng.standard_normal((t, n))
    p50 = c50 - spread
    p20 = c50 + 0.05 + 0.02 * rng.standard_normal((t, n))          # skew independent of the drift
    secid = np.arange(500001, 500001 + n)
    rows = []
    for delta, iv in ((50, c50), (-50, p50), (-20, p20)):
        rows.append(pd.DataFrame({"secid": np.tile(secid, t), "date": np.repeat(dates, n),
                                  "delta": delta, "impl_volatility": iv.ravel()}))
    vsurf = pd.concat(rows, ignore_index=True)
    hvol = pd.DataFrame({"secid": np.tile(secid, t), "date": np.repeat(dates, n), "volatility": rv.ravel()})
    link = pd.DataFrame({"secid": secid, "permno": np.arange(10001, 10001 + n),
                         "sdate": pd.Timestamp("1990-01-01"), "edate": pd.NaT, "score": 1})
    return {"optm_vsurf": vsurf, "optm_hvol": hvol, "optm_crsp_link": link}
