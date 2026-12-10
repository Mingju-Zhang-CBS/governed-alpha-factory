# Governed Alpha Factory: results

> **Erratum (2026-12-09):** sections 1–3 below are the original release, computed with flat costs that
> were double-counted (an effective 20 bp per traded dollar). Corrected numbers and the full change list
> are in [costs/REPORT_COSTS.md](costs/REPORT_COSTS.md); the README uses corrected numbers. The frozen
> selection, holdout tag and every qualitative conclusion are unchanged. The figure uses corrected costs.

Evidence label: **licensed-aggregate** (portfolio-level statistics computed from CRSP, Compustat
and I/B/E/S via WRDS; no security-level data is published). Benchmarks: Fama-French 5 factors and
momentum from the public Ken French data library.

Design: top 3,000 U.S. common stocks by market cap, price ≥ $5, monthly rebalancing,
industry-neutral rank-weighted long-short, 10 bp half-spread costs, delay of one month between
information and holding. Splits fixed before evaluation: research 2000–2015, validation
2016–2020, holdout 2021-01 to 2024-12 (48 months). Rules: [PREREGISTRATION](../docs/PREREGISTRATION.md).
The holdout was opened once, after the selection was committed and tagged `holdout-freeze`.

## 1. Research period (2000–2015): 13 trials, one survivor

| | Count |
|---|---|
| Factors evaluated (all recorded in the trial ledger) | 13 |
| Single-test t > 1.96 | 2 (gross profitability, asset growth) |
| Harvey-Liu-Zhu t > 3 | 1 |
| Benjamini-Yekutieli FDR (10%) | 1 |
| Romano-Wolf step-down p < 0.05 | 1 |
| Deflated Sharpe > 0.95 | 1 |

Gross profitability (Novy-Marx 2013): IR 0.90, t = 3.58, FF5+UMD alpha t = 4.15. Asset growth passes a
single test (t = 2.53), and its Romano-Wolf p is 0.069. Momentum is weak over this window
(t = 0.36, the 2009 crash). Short-term reversal is consumed by turnover (138% a month). Accruals is
negative after 2000, as later literature reports. Full table: [research/RESEARCH_VERDICT.md](research/RESEARCH_VERDICT.md).

## 2. Validation (2016–2020): selection of the combination method

| Set (members after 0.5 correlation cap) | Chosen method | Validation IR | t |
|---|---|---:|---:|
| governed: gross profitability | ew | 1.01 | 2.26 |
| naive: + asset growth | mvo_lw | 0.62 | 1.37 |
| kitchen sink: + book-to-market, illiquidity, analyst revision, reversal | mvo_lw | 0.29 | 0.66 |

Gross profitability was the only factor with a positive validation t above 1. Asset growth
reversed (t = −1.69).

## 3. Holdout (2021–2024, opened once)

![Combined portfolios](holdout/combined_portfolios.png)

| Set | IR | t | Ann. return | Max drawdown | FF5+UMD alpha t |
|---|---:|---:|---:|---:|---:|
| governed | 0.44 | 0.88 | 4.3% | −16.5% | 0.10 |
| naive | 0.69 | 1.38 | 6.3% | −13.7% | 0.55 |
| kitchen sink | 0.66 | 1.32 | 6.4% | −18.3% | 0.46 |

**The pre-registered primary hypothesis (governed IR > kitchen-sink IR) is not supported.**

Post-hoc diagnostics (not pre-registered, [posthoc_diagnostics.json](holdout/posthoc_diagnostics.json)):
- Paired monthly differences: governed − naive t = −0.67; governed − kitchen sink t = −0.53. The
  holdout cannot distinguish the three rules.
- With 48 months, a portfolio needs an IR of about 1.0 to reach t = 2. All three sets
  are below that, so the holdout has little power for the comparison it was designed for.

## 4. What the evidence supports

1. **The multiple-testing layer did its narrow job.** Of two single-test discoveries, the one it
   rejected (asset growth) reversed sign in validation. The one it kept (gross profitability) stayed
   positive in validation and holdout.
2. **Its benefit for the combined portfolio is not demonstrated.** Four years of holdout are too
   short to rank portfolios whose true IRs differ by a few tenths.
3. **The surviving factor's holdout return is factor exposure.** Gross profitability's
   holdout alpha against FF5+UMD is ≈ 0 (t = 0.10). Its return is captured by the profitability factor
   (RMW), consistent with a published anomaly being absorbed into the benchmark.
4. **In-sample fit is not a forecast.** Weights were fit on 2000–2015, where the kitchen sink
   looks best. That ranking flipped in validation and narrowed in the holdout.
5. **Unselected factors can do well later.** Analyst revision had research t = 0.28 and
   holdout t = 3.05. Re-selecting it now would use the holdout and is not done.

## Extensions

- [Option-implied signals](options/REPORT_OPTIONS.md): strong research signals that fail a pre-specified
  timing check and are unstable out of sample.
- [Measured transaction costs and erratum](costs/REPORT_COSTS.md).
- [Machine-learning combination](ml/REPORT_ML.md): higher prediction accuracy without stable net value;
  the validation and reused-holdout windows disagree.

## Limitations

Monthly frequency and a fixed 10 bp cost; one U.S. universe; literature factors only (no generated
candidates yet); option signals evaluated only at monthly frequency; CRSP legacy annual file ends in 2024; the holdout is short. These define the next
stages rather than qualifying the reported numbers.
