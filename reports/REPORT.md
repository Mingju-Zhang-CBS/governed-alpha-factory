# Governed Alpha Factory: results

> **Erratum (2026-12-09), restated 2026-12-10:** the first release double-counted flat transaction costs
> (an effective 20 bp per traded dollar). Every number in this report now uses corrected 10 bp costs.
> The [cost report](costs/REPORT_COSTS.md) lists every change, and the original values remain in its
> erratum tables and in git history. The frozen selection, its weights and the holdout tag were not
> changed, and no qualitative conclusion reverses. The CSV files in `research/`, `validation/` and
> `holdout/` are the original stage outputs, kept as released. The corrected equivalents are
> [frozen_portfolios_recosted.csv](costs/frozen_portfolios_recosted.csv),
> [factor_costs_by_period.csv](costs/factor_costs_by_period.csv) and
> [erratum_research_n13.csv](costs/erratum_research_n13.csv).

Evidence label: **licensed-aggregate** (portfolio-level statistics computed from CRSP, Compustat
and I/B/E/S via WRDS; no security-level data is published). Benchmarks: Fama-French 5 factors and
momentum from the public Ken French data library.

Design: top 3,000 U.S. common stocks by market cap, price ≥ $5, monthly rebalancing,
industry-neutral rank-weighted long-short, 10 bp half-spread costs, delay of one month between
information and holding. Splits fixed before evaluation: research 2000–2015, validation
2016–2020, holdout 2021-01 to 2024-12 (48 months). Rules: [PREREGISTRATION](../docs/PREREGISTRATION.md).
The holdout was opened once, after the selection was committed and tagged `holdout-freeze`.

## 1. Research period (2000–2015): 13 trials, one survivor

| | Count (corrected costs) | Original release |
|---|---|---|
| Factors evaluated (all recorded in the trial ledger) | 13 | 13 |
| Single-test t > 1.96 | 4 (gross profitability, asset growth, net issuance, low turnover) | 2 |
| Harvey-Liu-Zhu t > 3 | 1 | 1 |
| Benjamini-Yekutieli FDR (10%) | 2 (gross profitability, asset growth) | 1 |
| Romano-Wolf step-down p < 0.05 | 2 (gross profitability, asset growth) | 1 |
| Deflated Sharpe > 0.95 | 1 | 1 |
| **Passes every correction (governed rule)** | **1: gross profitability** | 1 |

Gross profitability (Novy-Marx 2013): IR 0.94, t = 3.73, FF5+UMD alpha t = 4.45, DSR 0.970.
Asset growth now has t = 2.81 and passes Romano-Wolf (p = 0.033) and BY, but fails the Deflated
Sharpe (0.885). It is rejected by a narrower margin than in the original run, where its
Romano-Wolf p was 0.069. Momentum is weak over this window (t = 0.69, the 2009 crash). Short-term
reversal is consumed by turnover (138% a month). Accruals is negative after 2000 (t = −0.18), as
later literature reports. Original verdict table: [research/RESEARCH_VERDICT.md](research/RESEARCH_VERDICT.md).

## 2. Validation (2016–2020): selection of the combination method

| Set (members after 0.5 correlation cap) | Chosen method | Validation IR | t |
|---|---|---:|---:|
| governed: gross profitability | ew | 1.04 | 2.33 |
| naive: + asset growth | mvo_lw | 0.68 | 1.52 |
| kitchen sink: + book-to-market, illiquidity, analyst revision, reversal | mvo_lw | 0.45 | 1.00 |

Gross profitability has the highest validation t (2.33). Short-term reversal is the only other
factor above 1 (t = 1.15). Asset growth reversed (t = −1.49).

## 3. Holdout (2021–2024, opened once)

![Combined portfolios](holdout/combined_portfolios.png)

| Set | IR | t | Ann. return | Max drawdown | FF5+UMD alpha t |
|---|---:|---:|---:|---:|---:|
| governed | 0.48 | 0.96 | 4.6% | −16.2% | 0.18 |
| naive | 0.75 | 1.51 | 6.8% | −13.1% | 0.70 |
| kitchen sink | 0.80 | 1.59 | 7.7% | −16.6% | 0.75 |

**The pre-registered primary hypothesis (governed IR > kitchen-sink IR) is not supported.**

Post-hoc diagnostics (not pre-registered, [posthoc_diagnostics.json](holdout/posthoc_diagnostics.json)):
- Paired monthly differences: governed − naive t = −0.74; governed − kitchen sink t = −0.76. The
  holdout cannot distinguish the three rules.
- With 48 months, a portfolio needs an IR of about 1.0 to reach t = 2. All three sets
  are below that, so the holdout has little power for the comparison it was designed for.

## 4. What the evidence supports

1. **The multiple-testing layer did its narrow job.** The three factors that passed a single test but
   not every correction were at or below zero in validation: asset growth IR −0.66, net issuance
   0.01, low turnover −0.47. The one it kept, gross profitability, stayed positive in validation and
   holdout.
2. **Its benefit for the combined portfolio is not demonstrated.** Four years of holdout are too
   short to rank portfolios whose true IRs differ by a few tenths.
3. **The surviving factor's holdout return is factor exposure.** Gross profitability's
   holdout alpha against FF5+UMD is ≈ 0 (t = 0.18). Its return is captured by the profitability factor
   (RMW), consistent with a published anomaly being absorbed into the benchmark.
4. **In-sample fit is not a forecast.** Weights were fit on 2000–2015, where the kitchen sink
   looks best. That ranking flipped in validation and flipped back, within noise, in the holdout.
5. **Unselected factors can do well later.** Analyst revision had research t = 1.27 and
   holdout t = 3.59. Re-selecting it now would use the holdout and is not done.

## Extensions

- [Option-implied signals](options/REPORT_OPTIONS.md): strong research signals that fail a pre-specified
  timing check and are unstable out of sample.
- [Measured transaction costs and erratum](costs/REPORT_COSTS.md).
- [Machine-learning combination](ml/REPORT_ML.md): higher prediction accuracy without stable net value;
  the validation and reused-holdout windows disagree.
- [One-shot 2025 test](fresh2025/REPORT_FRESH2025.md): every frozen portfolio loses as the profitability
  premium reverses; no comparison is significant.

## Limitations

Monthly frequency; spread costs without market impact; one U.S. universe; literature factors only (no generated
candidates yet); option signals evaluated only at monthly frequency; the holdout is short. These define the next
stages rather than qualifying the reported numbers.
