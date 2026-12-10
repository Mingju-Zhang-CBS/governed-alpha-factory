"""Walk-forward machine-learning combination of signals (docs/PREREGISTRATION_ML.md)."""
from dataclasses import dataclass
from typing import Callable

import numpy as np
import pandas as pd

TRAIN_START = pd.Timestamp("2000-01-31")
FIRST_YEAR = 2005


def rank_features(panel: pd.DataFrame, signals: pd.DataFrame) -> pd.DataFrame:
    """Per-date percentile rank minus 0.5 within the universe; missing -> 0 (neutral)."""
    u = panel["in_universe"].astype(bool)
    sig = signals.where(u, axis=0)
    ranked = sig.groupby(panel["date"]).rank(pct=True) - 0.5
    return ranked.fillna(0.0).where(u, axis=0)


def rank_target(panel: pd.DataFrame) -> pd.Series:
    y = panel["fwd_ret"].where(panel["in_universe"])
    return y.groupby(panel["date"]).rank(pct=True) - 0.5


@dataclass
class Spec:
    name: str
    params: dict
    make: Callable | None                      # None = fitting-free composite


def ridge(alpha):
    from sklearn.linear_model import Ridge
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    return Spec(f"ridge_a{alpha}", {"alpha": alpha},
                lambda: make_pipeline(StandardScaler(), Ridge(alpha=alpha)))


def gbm(leaves, trees):
    from lightgbm import LGBMRegressor
    return Spec(f"gbm_l{leaves}_t{trees}", {"num_leaves": leaves, "n_estimators": trees},
                lambda: LGBMRegressor(num_leaves=leaves, n_estimators=trees, learning_rate=0.05,
                                      min_child_samples=1000, subsample=0.8, subsample_freq=1,
                                      colsample_bytree=0.8, random_state=7, n_jobs=8, verbose=-1))


EW = Spec("ew_composite", {}, None)
GRID = {"ridge": [ridge(a) for a in (1, 10, 100, 1000)],
        "gbm": [gbm(l, t) for l in (15, 63) for t in (100, 300)]}


def walk_forward(X: pd.DataFrame, y: pd.Series, dates: pd.Series, spec: Spec,
                 last_year: int, first_year: int = FIRST_YEAR) -> tuple[pd.Series, pd.DataFrame]:
    """Annual refits; year-Y predictions use formation dates <= November of Y-1."""
    rows = X.notna().all(axis=1)
    pred = pd.Series(np.nan, index=X.index)
    importance = {}
    for year in range(first_year, last_year + 1):
        target_rows = rows & (dates.dt.year == year)
        if not target_rows.any():
            continue
        if spec.make is None:
            pred[target_rows] = X[target_rows].mean(axis=1)
            continue
        cutoff = pd.Timestamp(f"{year - 1}-11-30")
        train = rows & y.notna() & (dates >= TRAIN_START) & (dates <= cutoff)
        model = spec.make()
        model.fit(X[train].to_numpy(), y[train].to_numpy())
        pred[target_rows] = model.predict(X[target_rows].to_numpy())
        est = model[-1] if hasattr(model, "steps") else model
        imp = getattr(est, "coef_", None)
        if imp is None:
            imp = est.booster_.feature_importance("gain")
            imp = imp / imp.sum()
        importance[year] = pd.Series(np.asarray(imp, dtype=float), index=X.columns)
    return pred, pd.DataFrame(importance).T


def monthly_ic(pred: pd.Series, panel: pd.DataFrame) -> pd.Series:
    d = pd.DataFrame({"p": pred, "r": panel["fwd_ret"], "date": panel["date"]}).dropna()
    return d.groupby("date").apply(lambda x: x["p"].rank().corr(x["r"].rank()), include_groups=False)
