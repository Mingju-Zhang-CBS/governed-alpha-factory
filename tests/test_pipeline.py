import numpy as np
import pandas as pd
import pytest

from gaf import engine, factors, governance
from gaf.config import Study
from gaf.data.panel import build_panel
from gaf.synthetic import make_inputs


@pytest.fixture(scope="module")
def inputs():
    return make_inputs(n_firms=150, start="2000-01-31", end="2012-12-31", seed=1)


def _signals(frames):
    panel = build_panel(frames, Study.load()).sort_values(["permno", "date"]).reset_index(drop=True)
    return panel, factors.compute(panel)


def test_no_lookahead(inputs):
    """Corrupting every input after a cutoff must not change any signal at or before it."""
    cutoff = pd.Timestamp("2008-06-30")
    base_panel, base = _signals(inputs)

    rng = np.random.default_rng(0)
    bad = {k: v.copy() for k, v in inputs.items()}
    m = bad["crsp_msf"]
    late = m["date"] > cutoff
    for c in ["ret", "prc", "vol", "shrout"]:
        m.loc[late, c] = m.loc[late, c].to_numpy()[rng.permutation(late.sum())]
    f = bad["comp_funda"]
    late_f = (f["datadate"] + pd.offsets.MonthEnd(6)) > cutoff        # visible after cutoff
    for c in ["at", "ceq", "revt", "cogs", "ib", "oancf"]:
        f.loc[late_f, c] = f.loc[late_f, c] * rng.uniform(0.1, 10, late_f.sum())
    bad_panel, corrupted = _signals(bad)

    keep_b = base_panel["date"] <= cutoff
    keep_c = bad_panel["date"] <= cutoff
    a = base[keep_b].set_index([base_panel.loc[keep_b, "permno"], base_panel.loc[keep_b, "date"]])
    b = corrupted[keep_c].set_index([bad_panel.loc[keep_c, "permno"], bad_panel.loc[keep_c, "date"]])
    pd.testing.assert_frame_equal(a.sort_index(), b.sort_index())


def test_weights_are_neutral(inputs):
    panel, sig = _signals(inputs)
    u = panel["in_universe"] & sig["mom_12_1"].notna()
    w = engine.neutral_weights(sig.loc[u, "mom_12_1"], panel.loc[u, "date"], panel.loc[u, "industry"])
    by_date = w.groupby(panel.loc[u, "date"])
    assert np.allclose(by_date.sum(), 0, atol=1e-10)
    assert np.allclose(by_date.apply(lambda x: x.abs().sum()), 1)


def test_romano_wolf_controls_nulls():
    rng = np.random.default_rng(3)
    nulls = pd.DataFrame(rng.normal(0, 0.02, (180, 20)))
    real = pd.Series(rng.normal(0.008, 0.02, 180), name="real")
    p = governance.romano_wolf(pd.concat([nulls, real], axis=1), draws=500)
    assert p["real"] < 0.05
    assert (p.drop("real") < 0.05).sum() <= 1


def test_deflated_sharpe_falls_with_trials():
    one = governance.deflated_sharpe(0.15, 180, 0, 3, n_trials=1, sr_var=0.003)
    many = governance.deflated_sharpe(0.15, 180, 0, 3, n_trials=500, sr_var=0.003)
    assert one > 0.95 > many


def test_ledger_is_append_only(tmp_path):
    led = governance.TrialLedger(tmp_path / "l.jsonl")
    led.record("x", {"a": 1}, "research", {"ir": 0.5})
    led.record("x", {"a": 2}, "research", {"ir": np.nan})
    assert len(led.frame()) == 2


def test_combination_weights_and_cap():
    from gaf import stages
    rng = np.random.default_rng(5)
    base = rng.normal(0.005, 0.02, 200)
    r = pd.DataFrame({"a": base, "b": base + rng.normal(0, 0.002, 200), "c": rng.normal(0.003, 0.03, 200)})
    verdict = pd.DataFrame({"t_stat": [3.5, 3.0, 2.0], "rw_p": [0.01, 0.02, 0.2],
                            "by_fdr_pass": [True, True, False], "dsr": [0.99, 0.97, 0.5]}, index=list("abc"))
    sets = stages.admit(r, verdict, cap=0.5)
    assert sets["governed"] == ["a", "b"]            # governance alone does not deduplicate
    assert sets["naive"] == ["a", "c"]                # correlation cap drops the near-copy b
    for m in stages.METHODS:
        w = stages.weights(r, ["a", "c"], m)
        assert (w >= 0).all()
        assert abs((r[["a", "c"]] @ w).std() * np.sqrt(12) - stages.TARGET_VOL) < 1e-9


def test_option_signals_no_lookahead():
    frames = make_inputs(n_firms=120, start="2000-01-31", end="2010-12-31", seed=2, options=True)
    cutoff = pd.Timestamp("2006-06-30")

    def sig(fr):
        panel = build_panel(fr, Study.load()).sort_values(["permno", "date"]).reset_index(drop=True)
        s = factors.compute(panel, factors.OPTION_REGISTRY)
        keep = panel["date"] <= cutoff
        return s[keep].set_index([panel.loc[keep, "permno"], panel.loc[keep, "date"]]).sort_index()

    base = sig(frames)
    bad = {k: v.copy() for k, v in frames.items()}
    rng = np.random.default_rng(1)
    for name, col in (("optm_vsurf", "impl_volatility"), ("optm_hvol", "volatility")):
        late = bad[name]["date"] > cutoff
        bad[name].loc[late, col] = rng.uniform(0.05, 3.0, late.sum())
    assert set(base.columns) == {f.name for f in factors.OPTION_REGISTRY}
    assert base["iv_spread"].notna().sum() > 1000
    pd.testing.assert_frame_equal(base, sig(bad))


def test_cost_charges_each_traded_dollar_one_half_spread():
    dates = pd.to_datetime(["2001-01-31", "2001-02-28", "2001-03-31"])
    rows = []
    for d, sig in zip(dates, ([1, 2, 3, 4], [4, 3, 2, 1], [4, 3, 2, 1])):   # full flip, then hold
        for i, s_ in enumerate(sig):
            rows.append({"permno": i, "date": d, "industry": 1, "fwd_ret": 0.0, "in_universe": True,
                         "sig": float(s_), "hs": 0.001 * (i + 1)})
    panel = pd.DataFrame(rows)
    flat = engine.evaluate(panel, panel["sig"], half_spread_bps=10)
    per = engine.evaluate(panel, panel["sig"], cost_col="hs")
    # month 2 flips a unit-gross book: sum |dw| = 2 (both legs), cost = 2 * 10 bp, not 4 * 10 bp
    assert np.isclose(flat["turnover"].iloc[1], 2.0)
    assert np.isclose(-flat["net"].iloc[1], 2.0 * 0.001)
    assert np.isclose(flat["net"].iloc[2], 0.0)
    w = np.array([-0.375, -0.125, 0.125, 0.375]) * (1 / 1.0)
    assert np.isclose(-per["net"].iloc[1], (2 * np.abs(w) * np.array([1, 2, 3, 4]) * 0.001).sum())


def test_ml_walk_forward_uses_only_realized_labels():
    from gaf import ml
    rng = np.random.default_rng(4)
    dates = pd.Series(np.repeat(pd.date_range("2000-01-31", "2008-12-31", freq="ME"), 50))
    X = pd.DataFrame(rng.normal(size=(len(dates), 3)), columns=list("abc"))
    y = pd.Series(0.3 * X["a"] + rng.normal(size=len(dates)))
    base, _ = ml.walk_forward(X, y, dates, ml.ridge(10), last_year=2008)
    # corrupt every label from December 2005 on and every feature after 2006: 2006 predictions
    # must not change (they may use labels only through November 2005)
    y2, X2 = y.copy(), X.copy()
    y2[dates >= "2005-12-01"] = rng.normal(size=(dates >= "2005-12-01").sum()) * 100
    X2.loc[dates >= "2007-01-01"] = 99.0
    bad, _ = ml.walk_forward(X2, y2, dates, ml.ridge(10), last_year=2008)
    yr = dates.dt.year
    assert np.allclose(base[yr == 2006], bad[yr == 2006])
    assert np.isnan(base[yr < ml.FIRST_YEAR]).all()
    assert not np.allclose(base[yr == 2007], bad[yr == 2007])     # sanity: corruption does bite later


def test_rank_features_neutral_fill_and_universe():
    from gaf import ml
    panel = pd.DataFrame({"date": pd.to_datetime(["2001-01-31"] * 4), "in_universe": [True, True, True, False],
                          "fwd_ret": [0.1, 0.0, -0.1, 0.5]})
    sig = pd.DataFrame({"a": [1.0, np.nan, 3.0, 9.0]})
    X = ml.rank_features(panel, sig)
    assert X["a"].tolist()[:3] == [0.0, 0.0, 0.5] and np.isnan(X["a"].iloc[3])
    assert ml.rank_target(panel).notna().sum() == 3


def test_ciz_mapping_chosen_on_2024():
    """CIZ rows map to the legacy layout; unit scale and filter variant are learned from 2024 only."""
    from gaf.fresh2025 import map_ciz
    dates = pd.to_datetime(["2024-06-28", "2024-07-31", "2025-01-31"])
    legacy = pd.DataFrame({"permno": [1, 1], "date": dates[:2], "ret": [0.01, 0.02], "prc": [10.0, 11.0],
                           "shrout": [5.0, 5.0], "vol": [3.0, 3.0], "dlret": [np.nan, np.nan]})
    ciz = pd.DataFrame({"permno": [1, 1, 1, 2], "date": [dates[0], dates[1], dates[2], dates[0]],
                        "ret": [0.01, 0.02, 0.03, 0.0], "retx": 0.0, "prc": [10.0, 11.0, 12.0, 5.0],
                        "shrout": 5000.0, "vol": 300.0, "cfacshr": 1.0, "siccd": 2834, "primaryexch": "Q",
                        "sharetype": "NS", "securitytype": "EQTY", "securitysubtype": "COM", "usincflg": "Y",
                        "issuertype": ["CORP", "CORP", "CORP", "CORP"], "conditionaltype": ["RW", "RW", "RW", "NW"],
                        "tradingstatusflg": "A"})
    out, info = map_ciz(ciz, legacy)
    assert info["chosen_variant"] == "common+RW"            # drops permno 2, which legacy does not have
    assert info["unit_scale_from_2024"] == {"shrout": 0.001, "vol": 0.01}
    row = out[out["date"] == pd.Timestamp("2025-01-31")].iloc[0]
    assert row["exchcd"] == 3 and row["shrout"] == 5.0 and row["ret"] == 0.03 and np.isnan(row["dlret"])

