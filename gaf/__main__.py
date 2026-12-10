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


def run_options(a):
    """Extension 1 (docs/PREREGISTRATION_OPTIONS.md)."""
    import json as _json
    from gaf import extensions, stages
    study = Study.load()
    if a.demo:
        from gaf.synthetic import make_inputs
        frames, ff = make_inputs(options=True), None
        out = a.output
        eq = stages.factor_returns(frames, out / "equity_returns.pkl", study)
        res = stages.window(eq, study, "research")
        tab = pd.DataFrame({n: {**stages.stats(res[n]), "skew": res[n].skew(), "kurt": res[n].kurt() + 3} for n in res}).T
        cfg = study["governance"]
        ver = governance.verdict(tab, governance.romano_wolf(res.dropna(), cfg["bootstrap_draws"], cfg["block_length_months"]), len(tab), cfg)
        members = stages.admit(res, ver, cfg["max_pairwise_corr"])["governed"]
        gw = stages.weights(res, members, "ew")
        opt = extensions.option_returns(frames, study, out / "option_returns.pkl")
        ledger = governance.TrialLedger(out / "trial_ledger.jsonl")
    else:
        from gaf.data.load import load_ff, load_private
        ff = load_ff(Path("data-public"))
        out = Path("reports") / "options"
        eq = pd.read_pickle(Path("local-runs/factor_returns.pkl"))
        frozen = _json.loads(stages.FROZEN.read_text())
        gw = pd.Series(frozen["governed"]["weights"])
        opt = extensions.option_returns(load_private(a.data), study, Path("local-runs/option_returns.pkl"))
        ledger = governance.TrialLedger(Path("local-runs/real-research/trial_ledger.jsonl"))
    summary = extensions.run(eq, opt, study, ledger, ff, gw, out)
    print(_json.dumps(summary, indent=2))
    sig = pd.read_csv(out / "option_signals_by_period.csv")
    print(sig.pivot(index="signal", columns="period", values="t_stat").round(2).to_string())
    print(pd.read_csv(out / "combination.csv")[["period", "portfolio", "ir", "t_stat"]].round(2).to_string())


def run_stage(stage: str, data: Path, out: Path):
    from gaf import stages
    from gaf.data.load import load_ff, load_private
    study = Study.load()
    ff = load_ff(Path("data-public"))
    r = stages.factor_returns(load_private(data) if not (out.parent / "factor_returns.pkl").exists() else {},
                              out.parent / "factor_returns.pkl", study)
    ledger = governance.TrialLedger(out.parent / "real-research" / "trial_ledger.jsonl")
    rep = Path("reports") / stage
    rep.mkdir(parents=True, exist_ok=True)
    if stage == "validation":
        verdict = pd.read_csv(Path("local-runs/real-research/research_verdict.csv"), index_col=0)
        table, frozen = stages.validation(r, verdict, study, ledger, ff)
        table.to_csv(rep / "validation_sets.csv", float_format="%.4f", index=False)
        singles = pd.DataFrame({n: stages.stats(stages.window(r, study, "validation")[n], ff) for n in r}).T
        singles.to_csv(rep / "validation_factors.csv", float_format="%.4f")
        print(table[["set", "method", "members", "ir", "t_stat", "max_dd", "ff6_alpha_t"]].round(3).to_string())
        print("frozen sha256:", stages.freeze(frozen, table))
    else:
        sets, singles = stages.holdout(r, study, ledger, ff)
        sets.to_csv(rep / "holdout_sets.csv", float_format="%.4f", index=False)
        singles.to_csv(rep / "holdout_factors.csv", float_format="%.4f")
        print(sets.round(3).to_string()); print(singles[["ir", "t_stat", "ff6_alpha_t"]].round(3).to_string())


def main(argv=None):
    ap = argparse.ArgumentParser(prog="gaf")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--data", type=Path)
    ap.add_argument("--output", type=Path, default=Path("local-runs/latest"))
    ap.add_argument("--stage", choices=["research", "validation", "holdout"], default="research")
    ap.add_argument("--extension", choices=["options"])
    a = ap.parse_args(argv)
    if a.extension == "options":
        return run_options(a)
    if a.data and a.stage != "research":
        return run_stage(a.stage, a.data, a.output)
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
