"""Figures and post-hoc diagnostics (labelled as such) from cached factor returns and frozen weights."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from gaf import stages
from gaf.config import Study


def main(cache=Path("local-runs/factor_returns.pkl"), out=Path("reports")):
    study = Study.load()
    r = pd.read_pickle(cache)
    r = r[r.index > pd.Timestamp(study["sample"]["start"])]
    frozen = json.loads(stages.FROZEN.read_text())
    combos = pd.DataFrame({k: stages.combine(r, pd.Series(v["weights"])) for k, v in frozen.items()})

    fig, ax = plt.subplots(figsize=(10, 4.8))
    colors = {"governed": "#1f5fa8", "naive": "#d08a1e", "kitchen_sink": "#7a7a7a"}
    rend, vend = pd.Timestamp(study["split"]["research_end"]), pd.Timestamp(study["split"]["validation_end"])
    seg = pd.Series(np.select([combos.index <= rend, combos.index <= vend], [0, 1], 2), index=combos.index)
    for k in ["governed", "naive", "kitchen_sink"]:
        lr = np.log1p(combos[k].fillna(0))
        cum = lr.groupby(seg).cumsum()                                        # restart at each period
        for i in range(3):
            ax.plot(cum[seg == i], label=k if i == 0 else None, color=colors[k], lw=1.8)
    ax.axvspan(rend, vend, color="#f2e6c9", alpha=0.6, label="validation (selection)")
    ax.axvspan(vend, combos.index.max(), color="#d9ead3", alpha=0.7, label="holdout (opened once)")
    ax.set_ylabel("cumulative log return within period\n(10% target vol, net of costs)")
    ax.set_title("Combined portfolios by admission rule (each period restarts at zero)")
    ax.legend(loc="upper left", fontsize=8)
    fig.tight_layout()
    fig.savefig(out / "holdout" / "combined_portfolios.png", dpi=150)
    plt.close(fig)

    # Post-hoc (not pre-registered): paired difference and detectable effect size in the holdout.
    hold = stages.window(combos, study, "holdout").dropna()
    rows = []
    for other in ["naive", "kitchen_sink"]:
        d = hold["governed"] - hold[other]
        rows.append({"comparison": f"governed - {other}", "months": len(d),
                     "ann_diff": d.mean() * 12, "t_stat": d.mean() / d.std(ddof=1) * np.sqrt(len(d))})
    n = len(hold)
    diag = {"paired_differences": rows, "holdout_months": n,
            "ir_needed_for_t2": 2 / np.sqrt(n / 12)}
    (out / "holdout" / "posthoc_diagnostics.json").write_text(json.dumps(diag, indent=2) + "\n")
    print(json.dumps(diag, indent=2))


if __name__ == "__main__":
    main()
