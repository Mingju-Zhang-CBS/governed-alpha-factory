"""Factor registry. Each factor is a published mechanism with an explicit information set.

Signals are oriented so that a higher value predicts a higher next-month return under the
cited hypothesis. A factor may only read columns available at the formation date.
"""
from dataclasses import dataclass
from typing import Callable

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class Factor:
    name: str
    family: str
    mechanism: str
    citation: str
    needs: tuple[str, ...]
    fn: Callable[[pd.DataFrame], pd.Series]


def _g(df):
    return df.groupby("permno", sort=False)


def _past(df, col, lag):
    """Value `lag` months ago, NaN when the monthly history has a gap."""
    prev = _g(df)[col].shift(lag)
    prev_date = _g(df)["date"].shift(lag)
    return prev.where(prev_date == df["date"] - pd.offsets.MonthEnd(lag))


def mom_12_1(df):
    lr = np.log1p(df["ret"])
    cum = _g(df.assign(lr=lr))["lr"].transform(lambda x: x.shift(1).rolling(11, min_periods=9).sum())
    return cum.where(_past(df, "ret", 11).notna())             # contiguous 12-month history


def reversal_1m(df):
    return -df["ret"]


def size(df):
    return -np.log(df["mktcap"])


def book_to_market(df):
    return (df["ceq"] / df["mktcap"].mul(1e-3)).where(df["ceq"] > 0)    # ceq $M, mktcap $000


def gross_profitability(df):
    return ((df["revt"] - df["cogs"]) / df["at"]).where(df["at"] > 0)


def asset_growth(df):
    return -(df["at"] / df["at_lag"] - 1).where(df["at_lag"] > 0)


def accruals(df):
    avg_at = (df["at"] + df["at_lag"]) / 2
    return -((df["ib"] - df["oancf"]) / avg_at).where(avg_at > 0)


def net_issuance(df):
    return -np.log(df["adj_shrout"] / _past(df, "adj_shrout", 12))


def low_volatility(df):
    return -_g(df)["ret"].transform(lambda x: x.rolling(36, min_periods=24).std())


def illiquidity(df):
    amihud = df["ret"].abs() / (df["prc"] * df["vol"]).replace(0, np.nan)
    return np.log(_g(df.assign(a=amihud))["a"].transform(lambda x: x.rolling(12, min_periods=9).mean()))


def low_turnover(df):
    turn = df["vol"] / df["shrout"]
    return -_g(df.assign(t=turn))["t"].transform(lambda x: x.rolling(12, min_periods=9).mean())


def analyst_revision(df):
    return (df["meanest"] - _past(df, "meanest", 3)) / df["prc"]


def low_dispersion(df):
    return -(df["stdev"] / df["meanest"].abs()).where(df["numest"] >= 2)


REGISTRY = [
    Factor("mom_12_1", "momentum", "Slow diffusion of firm news; investors underreact.",
           "Jegadeesh & Titman (1993)", ("ret",), mom_12_1),
    Factor("reversal_1m", "momentum", "Liquidity provision: last month's price pressure reverts.",
           "Jegadeesh (1990); Lehmann (1990)", ("ret",), reversal_1m),
    Factor("size", "control", "Small firms earn a premium (largely a control).",
           "Banz (1981)", ("mktcap",), size),
    Factor("book_to_market", "value", "Distress risk or overextrapolation of past growth.",
           "Fama & French (1992)", ("ceq", "mktcap"), book_to_market),
    Factor("gross_profitability", "quality", "Profitable firms are undervalued relative to book.",
           "Novy-Marx (2013)", ("revt", "cogs", "at"), gross_profitability),
    Factor("asset_growth", "investment", "Aggressive investors overpay; q-theory discount rates.",
           "Cooper, Gulen & Schill (2008)", ("at", "at_lag"), asset_growth),
    Factor("accruals", "quality", "Investors overweight the accrual part of earnings.",
           "Sloan (1996)", ("ib", "oancf", "at", "at_lag"), accruals),
    Factor("net_issuance", "investment", "Managers issue when overvalued, buy back when cheap.",
           "Pontiff & Woodgate (2008)", ("adj_shrout",), net_issuance),
    Factor("low_volatility", "risk", "Leverage-constrained investors bid up volatile stocks.",
           "Ang et al. (2006); Frazzini & Pedersen (2014)", ("ret",), low_volatility),
    Factor("illiquidity", "liquidity", "Compensation for price impact.",
           "Amihud (2002)", ("ret", "prc", "vol"), illiquidity),
    Factor("low_turnover", "liquidity", "High-turnover stocks are overpriced by speculators.",
           "Datar, Naik & Radcliffe (1998)", ("vol", "shrout"), low_turnover),
    Factor("analyst_revision", "analyst", "Underreaction to consensus revisions.",
           "Chan, Jegadeesh & Lakonishok (1996)", ("meanest", "prc"), analyst_revision),
    Factor("low_dispersion", "analyst", "Short-sale constraints plus disagreement overprice stocks.",
           "Diether, Malloy & Scherbina (2002)", ("stdev", "meanest", "numest"), low_dispersion),
]


def iv_skew(df):
    return -(df["iv_p20"] - df["iv_c50"])


def iv_spread(df):
    return df["iv_c50"] - df["iv_p50"]


def iv_minus_rv(df):
    return df["iv_c50"] - df["rv30"]


def d_iv_call_put(df):
    return (df["iv_c50"] - _past(df, "iv_c50", 1)) - (df["iv_p50"] - _past(df, "iv_p50", 1))


def _lagged(fn):
    def f(df):
        sig = fn(df)
        prev = sig.groupby(df["permno"], sort=False).shift(1)
        prev_date = df.groupby("permno", sort=False)["date"].shift(1)
        return prev.where(prev_date == df["date"] - pd.offsets.MonthEnd(1))
    return f


OPTION_PRIMARY = [
    Factor("iv_skew", "options", "Steep downside skew reflects informed pessimism.",
           "Xing, Zhang & Zhao (2010)", ("iv_p20", "iv_c50"), iv_skew),
    Factor("iv_spread", "options", "Put-call implied-vol spread reveals informed trading direction.",
           "Cremers & Weinbaum (2010)", ("iv_c50", "iv_p50"), iv_spread),
    Factor("iv_minus_rv", "options", "Realized-minus-implied volatility predicts returns negatively.",
           "Bali & Hovakimian (2009)", ("iv_c50", "rv30"), iv_minus_rv),
    Factor("d_iv_call_put", "options", "Call-IV rises predict highs, put-IV rises predict lows.",
           "An, Ang, Bali & Cakici (2014)", ("iv_c50", "iv_p50"), d_iv_call_put),
]
OPTION_LAGGED = [Factor(f.name + "_lag1", "options-timing", "Timing robustness: signal lagged one month.",
                        f.citation, f.needs, _lagged(f.fn)) for f in OPTION_PRIMARY]
OPTION_REGISTRY = OPTION_PRIMARY + OPTION_LAGGED
BY_NAME = {f.name: f for f in REGISTRY + OPTION_REGISTRY}


def compute(df: pd.DataFrame, factors=REGISTRY) -> pd.DataFrame:
    """Return a frame of raw signals aligned to df's index (df must be sorted by permno, date)."""
    out = {}
    for f in factors:
        if all(c in df.columns for c in f.needs):
            out[f.name] = f.fn(df).replace([np.inf, -np.inf], np.nan)
    return pd.DataFrame(out, index=df.index)
