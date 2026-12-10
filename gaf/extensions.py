"""Extension 1: option-implied signals, implementing docs/PREREGISTRATION_OPTIONS.md."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from gaf import engine, factors, governance, stages
from gaf.config import Study
from gaf.data.panel import build_panel

PRIMARY = [f.name for f in factors.OPTION_PRIMARY]
LAGGED = [f.name for f in factors.OPTION_LAGGED]


def option_returns(frames: dict, study: Study, cache: Path | None = None) -> pd.DataFrame:
    if cache is not None and cache.exists():
        return pd.read_pickle(cache)
    panel = build_panel(frames, study).sort_values(["permno", "date"]).reset_index(drop=True)
    sig = factors.compute(panel, factors.OPTION_REGISTRY)
    cost = study["costs"]["half_spread_bps_default"]
    out = pd.DataFrame({n: engine.evaluate(panel, sig[n], cost)["net"] for n in sig})
    coverage = (sig[PRIMARY].notna() & panel["in_universe"].to_numpy()[:, None]).groupby(panel["date"]).sum()
    if cache is not None:
        cache.parent.mkdir(parents=True, exist_ok=True)
        out.to_pickle(cache)
        coverage.to_pickle(cache.with_name(cache.stem + "_coverage.pkl"))
    return out


def run(equity: pd.DataFrame, options: pd.DataFrame, study: Study, ledger: governance.TrialLedger,
        ff: pd.DataFrame | None, governed_weights: pd.Series, out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    cfg = study["governance"]
    w = lambda df, p: stages.window(df, study, p)

    # 1. Research: record every option trial; judge the 4 primaries jointly with the 13 equity series.
    res_eq, res_opt = w(equity, "research"), w(options, "research")
    single = {}
    for n in options:
        s = stages.stats(res_opt[n], ff) | {"skew": res_opt[n].skew(), "kurt": res_opt[n].kurt() + 3}
        ledger.record(n, {"neutral": "industry", "extension": "options", "cost_accounting": "corrected-v2"}, "research", s)
        single[n] = s
    joint = pd.concat([res_eq, res_opt[PRIMARY]], axis=1)
    table = pd.DataFrame({n: {**stages.stats(joint[n]), "skew": joint[n].skew(), "kurt": joint[n].kurt() + 3}
                          for n in joint}).T
    rw = governance.romano_wolf(joint.dropna(), cfg["bootstrap_draws"], cfg["block_length_months"])
    verdict = governance.verdict(table, rw, len(joint.columns), cfg)
    dsr21 = governance.verdict(table, rw, len(joint.columns) + len(LAGGED), cfg)["dsr"]
    verdict["dsr_n21"] = dsr21
    verdict.to_csv(out / "research_joint_verdict.csv", float_format="%.4f")
    admitted = [n for n in PRIMARY if verdict.loc[n, "rw_p"] < 0.05 and verdict.loc[n, "by_fdr_pass"]
                and verdict.loc[n, "dsr"] > 0.95]

    # 2. Per-signal statistics in every period, with timing variants side by side.
    rows = []
    for period in ("research", "validation", "holdout"):
        o, e = w(options, period), w(equity, period)
        gov = stages.combine(e, governed_weights).rename("governed")
        bench = (gov.to_frame() if ff is None
                 else ff.drop(columns=["rf"], errors="ignore").join(gov, how="inner"))
        for n in options:
            s = stages.stats(o[n], ff)
            inc = engine.spanning_alpha(o[n], bench)
            rows.append({"period": "reused holdout" if period == "holdout" else period, "signal": n,
                         **s, "incr_alpha_t": inc["alpha_t"]})
    signals = pd.DataFrame(rows)
    signals.to_csv(out / "option_signals_by_period.csv", float_format="%.4f", index=False)

    # 3. Combination: governed equity members + admitted option signals, equal weights, research-scaled.
    members = list(governed_weights.index) + admitted
    allr = pd.concat([equity, options[admitted]], axis=1)
    w_combo = stages.weights(w(allr, "research"), members, "ew")
    combo = []
    for period in ("validation", "holdout"):
        a = w(allr, period)
        for label, ww in (("governed (frozen)", governed_weights), ("governed + options", w_combo)):
            combo.append({"period": "reused holdout" if period == "holdout" else period, "portfolio": label,
                          **stages.stats(stages.combine(a, ww), ff)})
    pd.DataFrame(combo).to_csv(out / "combination.csv", float_format="%.4f", index=False)

    summary = {"admitted": admitted, "joint_research_trials": len(joint.columns),
               "option_trials_recorded": len(options.columns), "combo_members": members}
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    return summary
