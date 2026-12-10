"""Pipeline: panel -> factors -> research-period trials -> governance verdict -> report.

    python -m gaf --demo                      # synthetic, runs anywhere
    python -m gaf --data private-data         # licensed WRDS extracts (aggregates only written)
The holdout period is never evaluated here; see docs/HOLDOUT.md.
"""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from gaf import engine, factors, governance
from gaf.config import Study
from gaf.data.panel import build_panel


def run(frames: dict, out: Path, label: str, study: Study | None = None,
        ff: pd.DataFrame | None = None) -> pd.DataFrame:
    study = study or Study.load()
    out.mkdir(parents=True, exist_ok=True)
    panel = build_panel(frames, study)
    panel = panel[panel["date"] >= pd.Timestamp(study["sample"]["start"]) - pd.offsets.MonthEnd(36)]
    panel = panel.sort_values(["permno", "date"]).reset_index(drop=True)
    signals = factors.compute(panel)

    research_end = pd.Timestamp(study["split"]["research_end"])
    start = pd.Timestamp(study["sample"]["start"])
    ledger = governance.TrialLedger(out / "trial_ledger.jsonl")
    cost = study["costs"]["half_spread_bps_default"]
    stats, monthly = {}, {}
    for name in signals:
        m = engine.evaluate(panel, signals[name], cost)
        m = m[(m.index > start) & (m.index <= research_end)]     # research window only
        if len(m) < 36:
            continue
        s = engine.summarize(m)
        ledger.record(name, {"neutral": "industry", "cost_bps": cost}, "research", s, note=label)
        stats[name], monthly[name] = s, m["net"]

    table = pd.DataFrame(stats).T
    if ff is not None:
        bench = ff.drop(columns=["rf"], errors="ignore")
        span = {n: engine.spanning_alpha(monthly[n], bench) for n in monthly}
        table["ff6_alpha_ann"] = [span[n]["alpha_ann"] for n in table.index]
        table["ff6_alpha_t"] = [span[n]["alpha_t"] for n in table.index]
    n_trials = len(ledger.frame().query("period == 'research'"))
    cfg = study["governance"]
    rw = governance.romano_wolf(pd.DataFrame(monthly), cfg["bootstrap_draws"], cfg["block_length_months"])
    v = governance.verdict(table, rw, n_trials, cfg).sort_values("t_stat", ascending=False)
    v.insert(0, "family", [factors.BY_NAME[i].family for i in v.index])
    v.to_csv(out / "research_verdict.csv", float_format="%.4f")
    (out / "summary.json").write_text(json.dumps({
        "label": label, "trials_recorded": int(n_trials), "factors_evaluated": len(v),
        "naive_pass": int(v["naive_pass"].sum()), "hlz_pass": int(v["hlz_pass"].sum()),
        "by_fdr_pass": int(v["by_fdr_pass"].sum()), "rw_pass": int((v["rw_p"] < 0.05).sum()),
        "dsr_pass": int((v["dsr"] > 0.95).sum())}, indent=2))
    _plot(pd.DataFrame(monthly), v, out / "research_cumulative.png", label)
    return v


def _plot(monthly, verdict, path, label):
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for name in verdict.index:
        survived = verdict.loc[name, "rw_p"] < 0.05
        ax.plot(monthly[name].cumsum(), lw=1.8 if survived else 0.8,
                alpha=1 if survived else 0.45, label=name if survived else None)
    ax.axhline(0, color="black", lw=0.6)
    ax.set_title(f"Research-period net long-short returns ({label}); bold = Romano-Wolf p < 0.05")
    ax.set_ylabel("cumulative monthly return")
    ax.legend(loc="upper left", fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="gaf")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--data", type=Path)
    ap.add_argument("--output", type=Path, default=Path("local-runs/latest"))
    a = ap.parse_args(argv)
    if a.demo:
        from gaf.synthetic import make_inputs
        v = run(make_inputs(), a.output, "synthetic")
    elif a.data:
        from gaf.data.load import load_ff, load_private
        ff = load_ff(Path("data-public")) if Path("data-public").exists() else None
        v = run(load_private(a.data), a.output, "licensed-aggregate", ff=ff)
    else:
        ap.error("choose --demo or --data")
    cols = [c for c in ["family", "ir", "t_stat", "ff6_alpha_t", "turnover", "naive_pass", "hlz_pass",
                        "by_fdr_pass", "rw_p", "dsr"] if c in v.columns]
    print(v[cols].round(3).to_string())


if __name__ == "__main__":
    main()
