"""One-shot evaluation on unseen 2025 data (docs/PREREGISTRATION_FRESH2025.md).

    python -m gaf.data.pull_2025 --user YOUR_WRDS_USERNAME      # after the freeze tag
    python -m gaf.fresh2025 --data private-data

Refuses to run unless the frozen selections match their content at tag `fresh-2025-freeze`.
"""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

from gaf import costs, engine, factors, governance, ml, stages
from gaf.config import ROOT, Study
from gaf.data.load import _clean, load_ff, load_private

TAG = "fresh-2025-freeze"
FROZEN_FILES = ("reports/frozen_selection.json", "reports/options/summary.json", "reports/ml/summary.json")
OUT = Path("reports/fresh2025")
CACHE = Path("local-runs/fresh2025.pkl")
WINDOWS = {"validation": ("2016-01-31", "2020-12-31"), "reused_holdout": ("2021-01-31", "2024-12-31"),
           "fresh_2025": ("2025-01-31", "2025-12-31"), "pooled_2021_2025": ("2021-01-31", "2025-12-31")}
OPTIONS_LAST = "2025-09-30"          # OptionMetrics on WRDS ends 2025-08-29 (formation), so returns to September
PUBLISHED_FLAT_REUSED = {"governed": 0.4789, "kitchen_sink": 0.7961, "naive": 0.7547}
EXCH = {"N": 1, "A": 2, "Q": 3}


def _sha(b: bytes) -> str:
    return hashlib.sha256(b.replace(b"\r\n", b"\n")).hexdigest()


def gate(tag: str = TAG) -> None:
    for f in FROZEN_FILES:
        tagged = subprocess.run(["git", "-C", str(ROOT), "show", f"{tag}:{f}"], capture_output=True, check=True).stdout
        if _sha((ROOT / f).read_bytes()) != _sha(tagged):
            raise RuntimeError(f"{f} differs from tag {tag}; refusing to open 2025")


def window(x, name):
    a, b = WINDOWS[name]
    return x[(x.index >= pd.Timestamp(a)) & (x.index <= pd.Timestamp(b))]


# ---------------------------------------------------------------- CIZ mapping, validated on 2024
def _keys(df):
    return set(zip(df["permno"].astype(int), (pd.to_datetime(df["date"]) + pd.offsets.MonthEnd(0))))


def map_ciz(ciz: pd.DataFrame, legacy: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """CIZ rows in the legacy column layout. Filter variant and unit scales are chosen on 2024."""
    c = ciz.copy()
    c["date"] = pd.to_datetime(c["date"])
    for col in ("ret", "retx", "prc", "shrout", "vol", "cfacshr", "siccd"):
        c[col] = pd.to_numeric(c[col], errors="coerce")
    common = (c["sharetype"].eq("NS") & c["securitysubtype"].eq("COM") & c["usincflg"].eq("Y")
              & c["issuertype"].isin(["ACOR", "CORP"]) & c["primaryexch"].isin(list(EXCH)))
    variants = {"common": common,
                "common+RW": common & c["conditionaltype"].eq("RW"),
                "common+active": common & c["tradingstatusflg"].eq("A"),
                "common+RW+active": common & c["conditionaltype"].eq("RW") & c["tradingstatusflg"].eq("A")}
    leg = legacy.assign(date=pd.to_datetime(legacy["date"]) + pd.offsets.MonthEnd(0))
    leg24 = leg[leg["date"].dt.year == 2024]
    lk = _keys(leg24)
    scores = {}
    for name, m in variants.items():          # order = fewer filters first; a filter must strictly help
        ck = _keys(c[m & (c["date"].dt.year == 2024)])
        both = len(lk & ck)
        f1 = 2 * both / (len(lk) + len(ck)) if (lk or ck) else 0.0
        scores[name] = {"legacy_rows_found": both / max(len(lk), 1), "ciz_rows_in_legacy": both / max(len(ck), 1),
                        "f1": f1}
    best = max(scores, key=lambda k: (round(scores[k]["f1"], 6), -list(variants).index(k)))
    c = c[variants[best]].copy()
    c["date"] = c["date"] + pd.offsets.MonthEnd(0)
    j = leg24.merge(c[c["date"].dt.year == 2024], on=["permno", "date"], suffixes=("_l", "_c"))
    scale = {}
    for col in ("shrout", "vol"):
        r = (j[f"{col}_l"] / j[f"{col}_c"]).replace([np.inf, -np.inf], np.nan).dropna()
        r = r[r > 0]
        scale[col] = float(10 ** np.round(np.log10(r.median()))) if len(r) else 1.0
        c[col] = c[col] * scale[col]
    nodl = j["dlret"].isna() if "dlret" in j else pd.Series(True, index=j.index)
    info = {"variant_scores_2024": scores, "chosen_variant": best, "unit_scale_from_2024": scale,
            "matched_rows_2024": int(len(j)),
            "ret_agree_1e-4_2024": float(((j["ret_l"] - j["ret_c"]).abs() < 1e-4)[nodl].mean()),
            "prc_agree_1pct_2024": float(((j["prc_l"].abs() / j["prc_c"].abs() - 1).abs() < 0.01).mean()),
            "shrout_agree_1pct_2024": float(((j["shrout_l"] / j["shrout_c"] - 1).abs() < 0.01).mean())}
    out = pd.DataFrame({"permno": c["permno"].astype(int), "date": c["date"], "shrcd": 11,
                        "exchcd": c["primaryexch"].map(EXCH), "siccd": c["siccd"], "dlstcd": np.nan,
                        "dlret": np.nan, "prc": c["prc"], "vol": c["vol"], "ret": c["ret"],
                        "shrout": c["shrout"], "cfacshr": c["cfacshr"], "retx": c["retx"]})
    return out, info


def _read(ext: Path, name: str) -> pd.DataFrame:
    df = pd.read_csv(ext / f"{name}.csv.gz", low_memory=False,
                     dtype={"ticker": str, "cusip": str, "oftic": str, "sym_root": str, "sym_suffix": str,
                            "gvkey": str, "ncusip": str, "tic": str})
    df.columns = [c.lower() for c in df.columns]
    return df


def load_frames(data: Path) -> tuple[dict, pd.DataFrame, dict]:
    frames = load_private(data)
    ext = data / "ext2025"
    info = {}
    ciz, info["ciz"] = map_ciz(_read(ext, "crsp_ciz"), frames["crsp_msf"])
    legacy = frames["crsp_msf"].assign(date=pd.to_datetime(frames["crsp_msf"]["date"]))
    frames["crsp_msf"] = pd.concat([legacy, ciz[ciz["date"] > "2024-12-31"]], ignore_index=True)
    for base in ("comp_funda", "ibes_statsum", "optm_vsurf", "optm_hvol"):
        frames[base] = pd.concat([frames[base], _clean(base, _read(ext, f"{base}_2025"))], ignore_index=True)
    for name in ("ccm_link", "ibes_crsp_link", "optm_crsp_link"):
        frames[name] = _clean(name, _read(ext, name))
    # Costs: 2025 symbols take the PERMNO of their last 2024 TAQ-CRSP link row.
    sym, lk = _read(ext, "iid_symbol_2025"), _read(ext, "taqm_last_link_2024")
    for d in (sym, lk):
        d["sym_suffix"] = d["sym_suffix"].fillna("")
    m = sym.merge(lk[["sym_root", "sym_suffix", "permno"]], on=["sym_root", "sym_suffix"], how="left")
    info["iid_2025_symbol_months_linked"] = float(m["permno"].notna().mean())
    m = m.dropna(subset=["permno"]).assign(permno=lambda x: x["permno"].astype(int))
    iid = pd.concat([pd.read_csv(data / "iid_spread.csv.gz"), m[["permno", "month", "es_pct_median", "days"]]],
                    ignore_index=True)
    return frames, iid, info


# ---------------------------------------------------------------- returns for every frozen object
def compute(data: Path) -> dict:
    if CACHE.exists():
        return pd.read_pickle(CACHE)
    from gaf.data.panel import build_panel
    base = Study.load()
    study = Study({**base.raw, "sample": {**base["sample"], "end": "2025-12-31"}})
    frames, iid, info = load_frames(data)
    panel = build_panel(frames, study).sort_values(["permno", "date"]).reset_index(drop=True)
    del frames
    panel, info["costs"] = costs.attach(panel, iid)
    sig = factors.compute(panel, factors.REGISTRY + factors.OPTION_PRIMARY)
    res = {"info": info, "flat10": {}, "measured": {}}
    for n in sig:
        res["flat10"][n] = engine.evaluate(panel, sig[n], half_spread_bps=10.0)["net"]
        res["measured"][n] = engine.evaluate(panel, sig[n], cost_col="hs_cost")["net"]
    u = panel["in_universe"] & (panel["date"].dt.year == 2025)
    opt = [f.name for f in factors.OPTION_PRIMARY]
    info["coverage_2025"] = {
        "universe_stock_months": int(u.sum()),
        "measured_spread_share": float((panel.loc[u, "hs_flag"] == "measured").mean()),
        "option_signal_share_by_month": sig.loc[u, opt].notna().all(axis=1).groupby(panel.loc[u, "date"]).mean()
        .round(3).rename(lambda d: d.strftime("%Y-%m")).to_dict()}

    chosen = json.loads((ROOT / "reports/ml/summary.json").read_text())["chosen_configs"]
    specs = {s.name: s for fam in ml.GRID.values() for s in fam} | {ml.EW.name: ml.EW}
    X, y, dates = ml.rank_features(panel, sig), ml.rank_target(panel), panel["date"]
    res["ml_flat10"], res["ml_measured"], res["ml_turnover"], res["ml_ic"] = {}, {}, {}, {}
    for label, cfg in chosen.items():
        pred, _ = ml.walk_forward(X, y, dates, specs[cfg], last_year=2025, first_year=2024)
        meas = engine.evaluate(panel, pred, cost_col="hs_cost")
        res["ml_measured"][label] = meas["net"]
        res["ml_flat10"][label] = engine.evaluate(panel, pred, half_spread_bps=10.0)["net"]
        res["ml_turnover"][label] = meas["turnover"]
        res["ml_ic"][label] = ml.monthly_ic(pred, panel)
        print(f"ml {label} done", flush=True)
    res = {k: (pd.DataFrame(v) if k != "info" else v) for k, v in res.items()}
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    pd.to_pickle(res, CACHE)
    return res


def _stats(x):
    x = x.dropna()
    if len(x) < 2:
        return {"months": len(x)}
    s = stages.stats(x)
    return {k: s[k] for k in ("months", "ann_ret", "ann_vol", "ir", "t_stat", "max_dd")}


def _paired(a, b):
    d = (a - b).dropna()
    if len(d) == 0:
        return {"months": 0, "diff_ann": np.nan, "t": np.nan}
    return {"months": len(d), "diff_ann": d.mean() * 12,
            "t": d.mean() / d.std(ddof=1) * np.sqrt(len(d)) if len(d) > 1 else np.nan}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=Path("private-data"))
    a = ap.parse_args(argv)
    gate()
    OUT.mkdir(parents=True, exist_ok=True)
    r = compute(a.data)
    ff = load_ff(Path("data-public"))
    frozen = json.loads((ROOT / "reports/frozen_selection.json").read_text())
    admitted = json.loads((ROOT / "reports/options/summary.json").read_text())["admitted"]
    hist_ml = pd.read_pickle(Path("local-runs/ml_monthly.pkl"))        # published 2005-2024 measured series

    base = Study.load()
    ports = {}
    for cm in ("flat10", "measured"):
        fr = r[cm]
        for name, spec in frozen.items():
            ports[(cm, name)] = stages.combine(fr, pd.Series(spec["weights"]))
        members = list(frozen["governed"]["weights"]) + admitted
        res_win = stages.window(fr, base, "research")
        w = stages.weights(res_win, members, "ew")
        combo = stages.combine(fr, w)
        ports[(cm, "governed+options")] = combo.where(combo.index <= pd.Timestamp(OPTIONS_LAST))
        for label in r[f"ml_{cm}"]:
            ports[(cm, label)] = r[f"ml_{cm}"][label]
    P = pd.DataFrame(ports)

    # 1. Reproduction check on 2021-2024 (flat 10 bp, refreshed links).
    repro = {n: round(float(_stats(window(P[("flat10", n)], "reused_holdout"))["ir"]), 4) for n in PUBLISHED_FLAT_REUSED}
    repro_ok = all(abs(repro[n] - v) <= 0.05 for n, v in PUBLISHED_FLAT_REUSED.items())

    # 2. Every frozen portfolio in 2025 (ML only exists from 2024 here; 2025 rows are the test).
    rows = []
    for (cm, name), x in P.items():
        rows.append({"cost_model": cm, "portfolio": name, **_stats(window(x, "fresh_2025"))})
    table = pd.DataFrame(rows)
    table.to_csv(OUT / "portfolios_2025.csv", float_format="%.4f", index=False)
    monthly = window(P, "fresh_2025")
    monthly.columns = [f"{cm}:{n}" for cm, n in monthly.columns]
    monthly.to_csv(OUT / "monthly_net_returns_2025.csv", float_format="%.5f")

    # 3. Pre-registered comparisons F1-F4, with sign agreement against earlier windows (measured history
    #    for ML comes from the published series; equity history is recomputed and checked above).
    def hist(cm, name, win):
        if name in hist_ml:                    # published ML history exists under measured costs only
            return window(hist_ml[name], win) if cm == "measured" else pd.Series(dtype=float)
        return window(P[(cm, name)], win)

    tests = [("F1a", "governed", "naive"), ("F1b", "governed", "kitchen_sink"), ("F2", "gbm", "governed"),
             ("F3", "gbm", "ew_composite"), ("F4", "governed+options", "governed")]
    comp = []
    for cm in ("flat10", "measured"):
        for tid, x, z in tests:
            fresh = _paired(window(P[(cm, x)], "fresh_2025"), window(P[(cm, z)], "fresh_2025"))
            row = {"test": tid, "cost_model": cm, "comparison": f"{x} - {z}", **fresh}
            for win in ("validation", "reused_holdout"):
                h = _paired(hist(cm, x, win), hist(cm, z, win))
                row[f"diff_ann_{win}"] = h["diff_ann"]
                row[f"agrees_{win}"] = (None if pd.isna(h["diff_ann"])
                                        else bool(np.sign(h["diff_ann"]) == np.sign(fresh["diff_ann"])))
            comp.append(row)
    comp = pd.DataFrame(comp)
    comp.to_csv(OUT / "preregistered_comparisons.csv", float_format="%.4f", index=False)

    # 4. Descriptive pooled 2021-2025 spanning regressions (48 of 60 months were used before).
    gov_m = pd.concat([window(hist("measured", "governed", "reused_holdout"), "reused_holdout"),
                       window(P[("measured", "governed")], "fresh_2025")]).rename("governed")
    pooled = {}
    for name in ("gbm", "ew_composite", "ridge", "governed"):
        x = pd.concat([hist("measured", name, "reused_holdout"), window(P[("measured", name)], "fresh_2025")])
        bench = ff.drop(columns=["rf"]).join(gov_m, how="inner") if name != "governed" else ff.drop(columns=["rf"])
        sp = engine.spanning_alpha(x, bench)
        pooled[name] = {"months": int(x.notna().sum()), "ir": _stats(x)["ir"],
                        "alpha_ann": sp["alpha_ann"], "alpha_t": sp["alpha_t"]}

    ledger = governance.TrialLedger(Path("local-runs/real-research/trial_ledger.jsonl"))
    seen = set(ledger.frame()["trial_id"]) if ledger.path.exists() else set()
    for (cm, name), x in P.items():
        spec = json.dumps({"factor": f"fresh:{name}", "params": {"cost_model": cm}}, sort_keys=True)
        if hashlib.sha256(f"{spec}|fresh_2025".encode()).hexdigest()[:12] in seen:
            continue                           # a documented re-run must not double-record
        ledger.record(f"fresh:{name}", {"cost_model": cm}, "fresh_2025", _stats(window(x, "fresh_2025")))

    summary = {"tag": TAG, "data_checks": r["info"], "reproduction_flat_2021_2024": {
        "recomputed": repro, "published": PUBLISHED_FLAT_REUSED, "within_0.05": repro_ok},
        "ml_turnover_2025": window(r["ml_turnover"], "fresh_2025").mean().round(3).to_dict(),
        "ml_mean_ic_2025": r["ml_ic"][(r["ml_ic"].index >= "2024-12-31") & (r["ml_ic"].index <= "2025-11-30")]
        .mean().round(4).to_dict(),
        "pooled_2021_2025_measured_descriptive": pooled}
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2, default=str) + "\n")
    print(json.dumps({k: summary[k] for k in ("reproduction_flat_2021_2024", "ml_turnover_2025", "ml_mean_ic_2025")},
                     indent=2, default=str))
    print(table.round(3).to_string())
    print(comp.round(3).to_string())


if __name__ == "__main__":
    main()
