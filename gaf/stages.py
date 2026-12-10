"""Validation and holdout stages, implementing docs/PREREGISTRATION.md.

Factor monthly returns are computed once for the whole sample and cached under local-runs/
(never committed). Every stage function slices to its own window; the holdout slice is only
reachable through `holdout()`, which verifies the committed freeze file first.
"""
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

from gaf import engine, factors, governance
from gaf.config import ROOT, Study
from gaf.data.panel import build_panel

FROZEN = ROOT / "reports" / "frozen_selection.json"
METHODS = ("ew", "ivol", "mvo_lw")
TARGET_VOL = 0.10


def factor_returns(frames: dict, cache: Path, study: Study) -> pd.DataFrame:
    if cache.exists():
        return pd.read_pickle(cache)
    panel = build_panel(frames, study).sort_values(["permno", "date"]).reset_index(drop=True)
    sig = factors.compute(panel)
    cost = study["costs"]["half_spread_bps_default"]
    out = pd.DataFrame({n: engine.evaluate(panel, sig[n], cost)["net"] for n in sig})
    cache.parent.mkdir(parents=True, exist_ok=True)
    out.to_pickle(cache)
    return out


def window(r: pd.DataFrame, study: Study, period: str) -> pd.DataFrame:
    start = pd.Timestamp(study["sample"]["start"])
    rend = pd.Timestamp(study["split"]["research_end"])
    vend = pd.Timestamp(study["split"]["validation_end"])
    bounds = {"research": (start, rend), "validation": (rend, vend), "holdout": (vend, pd.Timestamp.max)}
    lo, hi = bounds[period]
    return r[(r.index > lo) & (r.index <= hi)]


def admit(research: pd.DataFrame, verdict: pd.DataFrame, cap: float) -> dict:
    v = verdict.drop(index="size", errors="ignore").sort_values("t_stat", ascending=False)
    governed = v.index[(v["rw_p"] < 0.05) & v["by_fdr_pass"] & (v["dsr"] > 0.95)].tolist()
    corr = research.corr()

    def capped(names):
        kept = []
        for n in names:
            if all(abs(corr.loc[n, k]) < cap for k in kept):
                kept.append(n)
        return kept

    return {"governed": governed,
            "naive": capped(v.index[v["t_stat"] > 1.96].tolist()),
            "kitchen_sink": capped(v.index.tolist())}


def weights(research: pd.DataFrame, names: list, method: str) -> pd.Series:
    r = research[names].dropna()
    vol = r.std()
    if method == "ew" or len(names) == 1:
        w = pd.Series(1.0, index=names)
    elif method == "ivol":
        w = 1 / vol
    else:
        s = r.cov().to_numpy()
        s = 0.5 * s + 0.5 * np.diag(np.diag(s))
        raw = pd.Series(np.linalg.solve(s, r.mean().to_numpy()), index=names).clip(lower=0)
        w = raw if raw.sum() > 0 else 1 / vol
    w = w / w.sum()
    scale = TARGET_VOL / ((r @ w).std() * np.sqrt(12))
    return w * scale


def combine(r: pd.DataFrame, w: pd.Series) -> pd.Series:
    sub = r[w.index]
    return (sub.fillna(0) @ w).where(sub.notna().any(axis=1))


def stats(r: pd.Series, ff: pd.DataFrame | None = None) -> dict:
    r = r.dropna()
    sd = r.std(ddof=1)
    wealth = (1 + r).cumprod()
    out = {"months": len(r), "ann_ret": r.mean() * 12, "ann_vol": sd * np.sqrt(12),
           "ir": r.mean() / sd * np.sqrt(12), "t_stat": r.mean() / sd * np.sqrt(len(r)),
           "max_dd": float((wealth / wealth.cummax() - 1).min())}
    if ff is not None:
        a = engine.spanning_alpha(r, ff.drop(columns=["rf"], errors="ignore"))
        out.update(ff6_alpha_ann=a["alpha_ann"], ff6_alpha_t=a["alpha_t"])
    return out


def validation(r: pd.DataFrame, verdict: pd.DataFrame, study: Study, ledger: governance.TrialLedger,
               ff: pd.DataFrame | None) -> tuple[pd.DataFrame, dict]:
    res, val = window(r, study, "research"), window(r, study, "validation")
    sets = admit(res, verdict, study["governance"]["max_pairwise_corr"])
    rows, frozen = [], {}
    for name, members in sets.items():
        best = None
        for m in METHODS:
            w = weights(res, members, m)
            s = stats(combine(val, w), ff)
            ledger.record(f"combo:{name}", {"method": m, "members": members}, "validation", s)
            rows.append({"set": name, "method": m, "members": ", ".join(members), **s})
            if best is None or s["ir"] > best[1] + 1e-12:
                best = (m, s["ir"], w)
        frozen[name] = {"method": best[0], "members": members,
                        "weights": {k: float(v) for k, v in best[2].items()}}
    for n in r.columns:                                   # individual factors, for the record
        ledger.record(n, {"neutral": "industry"}, "validation", stats(val[n], ff))
    return pd.DataFrame(rows), frozen


def freeze(frozen: dict, sets_table: pd.DataFrame) -> str:
    FROZEN.parent.mkdir(parents=True, exist_ok=True)
    FROZEN.write_bytes((json.dumps(frozen, indent=2, sort_keys=True) + "\n").encode())
    return hashlib.sha256(FROZEN.read_bytes()).hexdigest()


def _committed_hash() -> str:
    rel = FROZEN.relative_to(ROOT).as_posix()
    tagged = subprocess.run(["git", "-C", str(ROOT), "show", f"holdout-freeze:{rel}"],
                            capture_output=True, check=True).stdout
    return hashlib.sha256(tagged.replace(b"\r\n", b"\n")).hexdigest()


def holdout(r: pd.DataFrame, study: Study, ledger: governance.TrialLedger,
            ff: pd.DataFrame | None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Open the holdout. Refuses unless the frozen selection matches the tagged commit."""
    local = hashlib.sha256(FROZEN.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    if local != _committed_hash():
        raise RuntimeError("frozen_selection.json differs from tag holdout-freeze; refusing to open holdout")
    frozen = json.loads(FROZEN.read_text())
    hold = window(r, study, "holdout")
    sets = []
    for name, spec in frozen.items():
        w = pd.Series(spec["weights"])
        s = stats(combine(hold, w), ff)
        ledger.record(f"combo:{name}", {"method": spec["method"]}, "holdout", s)
        sets.append({"set": name, "method": spec["method"], "members": ", ".join(spec["members"]), **s})
    singles = pd.DataFrame({n: stats(hold[n], ff) for n in r.columns}).T
    return pd.DataFrame(sets), singles
