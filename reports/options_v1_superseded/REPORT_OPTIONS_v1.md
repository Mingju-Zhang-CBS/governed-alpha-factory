# Extension 1: option-implied signals

Evidence label: **licensed-aggregate** (OptionMetrics, CRSP via WRDS). Rules:
[PREREGISTRATION_OPTIONS.md](../../docs/PREREGISTRATION_OPTIONS.md), committed before any option data
was downloaded. Universe: the top-3,000 stocks with option data, about 2,000 names a month in
research and 2,400 in the holdout. Construction and 10 bp costs are identical to the equity study.

## Result in one paragraph

Option prices carry real information about next-month stock returns. All four signals have
positive gross predictability in 2000–2015, the strongest being the call-put implied-volatility
spread (gross t = 9.25, 43 bp a month, rank IC 0.033). That information is short-lived and expensive
to trade. Lagged one month, the spread's gross return falls to 9 bp. Monthly turnover is 107–161%,
so costs remove most of the edge. After 2015 even the gross effect weakens. Under the pre-registered
rules, one signal is admitted, `iv_spread`, but it fails the pre-specified timing check and
subtracts value out of sample. **Option-implied signals do not add net value to the governed
equity portfolio at monthly frequency.**

## 1. Research admission (N = 17 joint trials)

| Signal | Net IR | Net t | HLZ | BY-FDR | Romano-Wolf p | DSR (N=17) | DSR (N=21) |
|---|---:|---:|:-:|:-:|---:|---:|---:|
| iv_spread (Cremers-Weinbaum) | 0.99 | 3.94 | ✓ | ✓ | 0.002 | 0.996 | 0.994 |
| iv_skew (Xing-Zhang-Zhao) | 0.51 | 2.02 | | | 0.214 | 0.587 | 0.545 |
| iv_minus_rv (Bali-Hovakimian) | −0.22 | −0.86 | | | 0.981 | 0.004 | 0.003 |
| d_iv_call_put (An-Ang-Bali-Cakici) | −0.37 | −1.47 | | | 0.981 | 0.001 | 0.001 |

**Side effect on the equity study.** With 17 trials instead of 13, gross profitability's Deflated
Sharpe falls from 0.960 to 0.949, just below the 0.95 admission line. The frozen equity selection
is not changed. The drop is recorded because it shows that significance depends on how many other
ideas have been tried.

## 2. Timing check (pre-specified) and gross diagnostics (post-hoc)

| Signal | Research gross t | Gross t, lagged 1 month | Net t, lagged 1 month | Turnover / month |
|---|---:|---:|---:|---:|
| iv_spread | 9.25 | 2.69 | −4.78 | 123% |
| iv_skew | 6.43 | 3.02 | −2.80 | 107% |
| iv_minus_rv | 2.81 | 1.13 | −2.79 | 124% |
| d_iv_call_put | 5.87 | −0.76 | −10.21 | 161% |

By the pre-registered net criterion, `iv_spread` fails the timing check: its lagged net t-statistic is
−4.78. The post-hoc gross columns show the mechanism. Most of the predictability is used up
within a month, which fits informed option trading that prices catch up with quickly. Some of it may
also come from the 15-minute gap between option and stock closes. The lagged signal keeps some
gross information, but not enough to pay for turnover.

## 3. Out of sample

| Signal | Validation net t | Reused-holdout net t | Incremental alpha t (validation) | Incremental alpha t (reused holdout) |
|---|---:|---:|---:|---:|
| iv_spread | −3.14 | −0.23 | −2.24 | −1.50 |
| iv_skew | −1.00 | −0.75 | −3.63 | 1.36 |
| iv_minus_rv | −3.99 | −0.66 | −4.60 | 0.47 |
| d_iv_call_put | −5.07 | −4.73 | −6.15 | −6.42 |

Incremental alpha controls for FF5 + UMD and the frozen governed equity portfolio (Newey-West).

| Portfolio | Validation IR | Reused-holdout IR |
|---|---:|---:|
| Governed equity (frozen) | 1.01 | 0.44 |
| Governed equity + iv_spread, equal weight | 0.39 | 0.34 |

The 2021–2024 window had already been opened for the equity study. For these signals it is a first
evaluation, and it is labelled as a reused holdout.

## What this extension shows

1. A strong, literature-backed gross signal (t = 9) can be worth nothing net once turnover and
   information decay are measured. Gross IC is not the decision metric.
2. A pre-specified timing variant separated signal content from implementation. Without it,
   `iv_spread` would have looked like a clear win (research net t = 3.9, every correction passed).
3. Trial counts accumulate across the whole research program, not within one script.

## Natural next step

The information decays within the month. A weekly rebalance with spread-based costs is the
appropriate test, and needs daily OptionMetrics and CRSP data. It would be a new pre-registered
study with its own untouched holdout, not a re-tuning of this one.

Files: [research_joint_verdict.csv](research_joint_verdict.csv) ·
[option_signals_by_period.csv](option_signals_by_period.csv) ·
[gross_net_turnover.csv](gross_net_turnover.csv) · [combination.csv](combination.csv)
