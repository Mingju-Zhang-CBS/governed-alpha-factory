"""Extension 3 runner (docs/PREREGISTRATION_ML.md).

    python -m gaf.ml_study --data private-data
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from gaf import costs, engine, factors, governance, ml, stages
from gaf.config import Study
from gaf.data.load import load_ff, load_private
from gaf.data.panel import build_panel

OUT = Path("reports/ml")
CACHE = Path("local-runs/ml_inputs.pkl")
LAST_YEAR = 2024


def inputs(data: Path, study: Study):
    if CACHE.exists():
        return pd.read_pickle(CACHE)
    panel = build_panel(load_private(data), study).sort_values(["permno", "date"]).reset_index(drop=True)
    panel, _ = costs.attach(panel, pd.read_csv(data / "iid_spread.csv.gz"))
    sig = factors.compute(panel, factors.REGISTRY + factors.OPTION_PRIMARY)
    X = ml.rank_features(panel, sig)
    y = ml.rank_target(panel)
    keep = ["permno", "date", "industry", "fwd_ret", "in_universe", "hs_cost"]
    res = {"panel": panel[keep], "X": X, "y": y}
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    pd.to_pickle(res, CACHE)
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("private-data"))
    a = ap.parse_args(argv)
    study = Study.load()
    OUT.mkdir(parents=True, exist_ok=True)
    ff = load_ff(Path("data-public"))
    d = inputs(a.data, study)
    panel, X, y, dates = d["panel"], d["X"], d["y"], d["panel"]["date"]
    ledger = governance.TrialLedger(Path("local-runs/real-research/trial_ledger.jsonl"))
    rend = pd.Timestamp(study["split"]["research_end"])

    # 1. Hyperparameters: walk-forward IC over 2005-2015 only (research), each configuration a trial.
    search, chosen = [], {}
    for family, specs in ml.GRID.items():
        best = None
        for spec in specs:
            pred, _ = ml.walk_forward(X, y, dates, spec, last_year=rend.year)
            ic = ml.monthly_ic(pred, panel)
            ic = ic[ic.index <= rend]
            row = {"family": family, "config": spec.name, "mean_ic": ic.mean(),
                   "ic_t": ic.mean() / ic.std() * np.sqrt(len(ic)), "months": len(ic)}
            ledger.record(f"ml:{spec.name}", {**spec.params, "extension": "ml"}, "research",
                          {k: v for k, v in row.items() if isinstance(v, (int, float))})
            search.append(row)
            if best is None or row["mean_ic"] > best[1]:
                best = (spec, row["mean_ic"])
            print(row, flush=True)
        chosen[family] = best[0]
    pd.DataFrame(search).to_csv(OUT / "hyperparameter_search_research.csv", float_format="%.5f", index=False)

    # 2. Frozen configurations, full walk-forward 2005-2024; portfolios net of measured and flat costs.
    models = {"ew_composite": ml.EW, "ridge": chosen["ridge"], "gbm": chosen["gbm"]}
    eq = pd.read_pickle(Path("local-runs/factor_returns.pkl"))
    frozen = json.loads(stages.FROZEN.read_text())
    gov = stages.combine(eq, pd.Series(frozen["governed"]["weights"])).rename("governed")
    rows, imps, monthly = [], {}, {}
    for label, spec in models.items():
        pred, imp = ml.walk_forward(X, y, dates, spec, last_year=LAST_YEAR)
        imps[label] = imp.mean()
        ic = ml.monthly_ic(pred, panel)
        meas = engine.evaluate(panel, pred, cost_col="hs_cost")
        flat = engine.evaluate(panel, pred, half_spread_bps=10.0)
        monthly[label] = meas["net"]
        for period in ("research", "validation", "holdout"):
            m, f = stages.window(meas, study, period), stages.window(flat, study, period)
            m = m[m.index >= pd.Timestamp(f"{ml.FIRST_YEAR}-02-28")]
            f = f[f.index >= pd.Timestamp(f"{ml.FIRST_YEAR}-02-28")]
            bench = ff.drop(columns=["rf"]).join(gov, how="inner")
            s = stages.stats(m["net"], ff)
            row = {"model": label, "config": spec.name,
                   "period": {"holdout": "reused holdout (3rd use)"}.get(period, period),
                   **s, "net_ir_flat10": stages.stats(f["net"])["ir"],
                   "gross_ir": stages.stats(m["gross"])["ir"], "turnover": m["turnover"].mean(),
                   "mean_ic": ic[ic.index.isin(m.index - pd.offsets.MonthEnd(1))].mean(),
                   "incr_alpha_t": engine.spanning_alpha(m["net"], bench)["alpha_t"]}
            rows.append(row)
            if period != "research":
                ledger.record(f"ml:{label}", {"config": spec.name}, period, s)
    table = pd.DataFrame(rows)
    table.to_csv(OUT / "ml_models_by_period.csv", float_format="%.4f", index=False)
    pd.DataFrame(imps).to_csv(OUT / "importance_mean_over_refits.csv", float_format="%.5f")
    pd.DataFrame(monthly).to_pickle(Path("local-runs/ml_monthly.pkl"))

    val = table[table.period == "validation"].set_index("model")["ir"]
    summary = {"chosen_configs": {k: v.name for k, v in models.items()},
               "primary_gbm_minus_ew_validation_ir": float(val["gbm"] - val["ew_composite"]),
               "selected_by_validation": val.idxmax()}
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    print(table[["model", "period", "ir", "t_stat", "net_ir_flat10", "gross_ir", "turnover", "mean_ic",
                 "incr_alpha_t"]].round(3).to_string())
    print(pd.DataFrame(imps).round(3).to_string())


if __name__ == "__main__":
    main()
