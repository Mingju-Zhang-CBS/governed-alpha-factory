"""Figures and post-hoc diagnostics (labelled as such) from cached factor returns and frozen weights."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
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

    rend, vend = pd.Timestamp(study["split"]["research_end"]), pd.Timestamp(study["split"]["validation_end"])
    periods = [("Research 2000-2015\nin-sample: weights estimated here", combos[combos.index <= rend]),
               ("Validation 2016-2020\nout-of-sample: method selected here", combos[(combos.index > rend) & (combos.index <= vend)]),
               ("Holdout 2021-2024\nout-of-sample: opened once", combos[combos.index > vend])]
    colors = {"governed": "#1f5fa8", "naive": "#d08a1e", "kitchen_sink": "#7a7a7a"}
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.6), gridspec_kw={"width_ratios": [16, 5, 4]})
    for i, (ax, (title, seg)) in enumerate(zip(axes, periods)):
        start = seg.index[0] - pd.offsets.MonthEnd(1)
        for k in ["governed", "naive", "kitchen_sink"]:
            r_ = seg[k].dropna()
            path = pd.concat([pd.Series([0.0], index=[start]), np.log1p(r_).cumsum()])  # starts at 0
            ir = r_.mean() / r_.std() * np.sqrt(12)
            ax.plot(path, color=colors[k], lw=1.8, label=f"{k}  IR {ir:.2f}")
        ax.axhline(0, color="black", lw=0.6)
        ax.set_title(title, fontsize=10)
        ax.legend(loc="upper left", fontsize=8, frameon=False)
        ax.tick_params(labelsize=8)
        ax.xaxis.set_major_locator(mdates.YearLocator(base=4 if i == 0 else 1))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
        if i == 0:
            ax.set_ylabel("cumulative log return\n(10% target vol, net of 10 bp costs)", fontsize=9)
    lo = min(axes[1].get_ylim()[0], axes[2].get_ylim()[0])
    hi = max(axes[1].get_ylim()[1], axes[2].get_ylim()[1])
    for ax in axes[1:]:
        ax.set_ylim(lo, hi)                                                   # out-of-sample panels share scale
    axes[1].set_facecolor("#fbf6ea")
    axes[2].set_facecolor("#eef6ec")
    fig.suptitle("Combined portfolios by admission rule: each period starts at zero", fontsize=12)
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
