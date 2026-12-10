"""Extension 2: stock-level costs and the cost-accounting erratum (docs/PREREGISTRATION_COSTS.md).

    python -m gaf.cost_study --data private-data
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from gaf import costs, engine, factors, governance, stages
from gaf.config import Study
from gaf.data.load import load_ff, load_private
from gaf.data.panel import build_panel

MODELS = {"flat10": dict(half_spread_bps=10.0), "measured": dict(cost_col="hs_cost"),
          "measured_x2pre": dict(cost_col="hs_cost_x2pre")}
PERIODS = ("research", "validation", "holdout")


def compute(data: Path, cache: Path, study: Study):
    if cache.exists():
        return pd.read_pickle(cache)
    panel = build_panel(load_private(data), study).sort_values(["permno", "date"]).reset_index(drop=True)
    panel, info = costs.attach(panel, pd.read_csv(data / "iid_spread.csv.gz"))
    names = factors.REGISTRY + factors.OPTION_PRIMARY
    sig = factors.compute(panel, names)
    res = {"info": info, "gross": {}, "turnover": {}}
    for m in MODELS:
        res[m] = {}
    for n in sig:
        for m, kw in MODELS.items():
            e = engine.evaluate(panel, sig[n], **kw)
            res[m][n] = e["net"]
        res["gross"][n], res["turnover"][n] = e["gross"], e["turnover"]
    res = {k: (pd.DataFrame(v) if k != "info" else v) for k, v in res.items()}
    cache.parent.mkdir(parents=True, exist_ok=True)
    pd.to_pickle(res, cache)
    return res


def ir(x):
    x = x.dropna()
    return x.mean() / x.std() * np.sqrt(12)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("private-data"))
    a = ap.parse_args(argv)
    study, out = Study.load(), Path("reports/costs")
    out.mkdir(parents=True, exist_ok=True)
    ff = load_ff(Path("data-public"))
    r = compute(a.data, Path("local-runs/cost_study.pkl"), study)
    win = lambda df, p: stages.window(df, study, p)

    # 1. Per-factor table: gross, flat 10 bp (corrected), measured, break-even half-spread.
    rows = []
    for p in PERIODS:
        g, t = win(r["gross"], p), win(r["turnover"], p)
        for n in g:
            row = {"period": p, "factor": n, "gross_ir": ir(g[n]), "turnover": t[n].mean(),
                   "breakeven_half_spread_bps": g[n].mean() / t[n].mean() * 1e4}
            for m in MODELS:
                row[f"net_ir_{m}"] = ir(win(r[m], p)[n])
            row["avg_cost_bps_measured"] = (g[n] - win(r["measured"], p)[n]).mean() * 1e4
            rows.append(row)
    table = pd.DataFrame(rows)
    table.to_csv(out / "factor_costs_by_period.csv", float_format="%.4f", index=False)

    # 2. Research verdicts under corrected flat and measured costs (N = 17, informational).
    cfg = study["governance"]
    verdicts = {}
    for m in ("flat10", "measured"):
        res = win(r[m], "research")
        tab = pd.DataFrame({n: {**stages.stats(res[n]), "skew": res[n].skew(), "kurt": res[n].kurt() + 3}
                            for n in res}).T
        rw = governance.romano_wolf(res.dropna(), cfg["bootstrap_draws"], cfg["block_length_months"])
        v = governance.verdict(tab, rw, len(res.columns), cfg)
        v.to_csv(out / f"research_verdict_{m}.csv", float_format="%.4f")
        verdicts[m] = [n for n in v.index if n != "size" and v.loc[n, "rw_p"] < 0.05
                       and v.loc[n, "by_fdr_pass"] and v.loc[n, "dsr"] > 0.95]

    # 3. Frozen portfolios re-costed (weights unchanged).
    frozen = json.loads(stages.FROZEN.read_text())
    port = []
    for m in MODELS:
        for p in PERIODS:
            rr = win(r[m], p)
            for name, spec in frozen.items():
                s = stages.stats(stages.combine(rr, pd.Series(spec["weights"])), ff)
                port.append({"cost_model": m, "period": p, "set": name, **s})
    pd.DataFrame(port).to_csv(out / "frozen_portfolios_recosted.csv", float_format="%.4f", index=False)

    summary = {"cost_info": r["info"], "governed_admission": verdicts}
    (out / "summary.json").write_text(json.dumps(summary, indent=2, default=str) + "\n")
    print(json.dumps(summary["governed_admission"], indent=2))
    print(r["info"]["median_half_spread_bps_by_year"])
    show = table[table.period == "research"].set_index("factor")
    print(show[["gross_ir", "net_ir_flat10", "net_ir_measured", "turnover", "breakeven_half_spread_bps",
                "avg_cost_bps_measured"]].round(2).to_string())
    print(pd.DataFrame(port).pivot_table(index=["set", "period"], columns="cost_model", values="ir").round(2).to_string())


if __name__ == "__main__":
    main()
