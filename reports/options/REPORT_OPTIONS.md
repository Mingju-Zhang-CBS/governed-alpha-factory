# Extension 1: option-implied signals (v2, corrected costs)

Evidence label: **licensed-aggregate** (OptionMetrics, CRSP via WRDS). Rules:
[PREREGISTRATION_OPTIONS.md](../../docs/PREREGISTRATION_OPTIONS.md), committed before any option data
was downloaded. v1 of this report used double-counted costs ([erratum](../costs/REPORT_COSTS.md)) and is
kept in [options_v1_superseded](../options_v1_superseded). Universe: top-3,000 stocks with option data,
about 2,000 names a month in research and 2,400 in the holdout. Costs: flat 10 bp half-spread, with
measured costs in the cost report.

## Result in one paragraph

Option prices carry strong information about next-month stock returns. The call-put
implied-volatility spread earns net research IR 1.65 (t = 6.60), and implied-volatility skew earns
IR 1.06 (t = 4.23). Both pass every multiple-testing correction with N = 17. Both fail the
pre-specified timing check: lagged by one month they are flat (t = −1.05 and 0.11), so the
information is used up within a month. Out of sample they are unstable. The spread is negative in
validation (t = −1.09) and modestly positive in the reused holdout (t = 1.18). Adding both to the
governed portfolio lowers validation IR (1.04 → 0.70) and raises reused-holdout IR (0.48 → 0.82).
Neither change is statistically meaningful. **At monthly frequency these signals are not a robust
addition. The evidence points to a faster rebalance, not to discarding them.**

## 1. Research admission (N = 17 joint trials, net of 10 bp)

| Signal | Net IR | Net t | Romano-Wolf p | BY-FDR | DSR (N=17) | DSR (N=21) |
|---|---:|---:|---:|:-:|---:|---:|
| iv_spread (Cremers-Weinbaum) | 1.65 | 6.60 | 0.000 | ✓ | 1.000 | 1.000 |
| iv_skew (Xing-Zhang-Zhao) | 1.06 | 4.23 | 0.000 | ✓ | 0.999 | 0.998 |
| d_iv_call_put (An-Ang-Bali-Cakici) | 0.55 | 2.20 | 0.136 | | 0.661 | 0.621 |
| iv_minus_rv (Bali-Hovakimian) | 0.24 | 0.97 | 0.584 | | 0.202 | 0.177 |

Gross profitability's DSR with N = 17 is 0.962 (0.970 with N = 13).

## 2. Timing check (pre-specified)

| Signal | Research net t | Lagged 1 month, research net t | Validation net t | Reused-holdout net t |
|---|---:|---:|---:|---:|
| iv_spread | 6.60 | −1.05 | −1.09 | 1.18 |
| iv_skew | 4.23 | 0.11 | 0.42 | 0.14 |
| d_iv_call_put | 2.20 | −5.50 | −1.57 | −1.78 |
| iv_minus_rv | 0.97 | −0.83 | −2.39 | 0.27 |

Both admitted signals lose their effect when lagged one month, so by the pre-registered rule they
are reported as **timing-sensitive**. The predictability is short-lived. Two explanations fit and
are not separated here: fast incorporation of informed option trading, and nonsynchronous
option/stock closes (Battalio & Schultz 2006).

## 3. Incremental value and combination

Incremental alpha t-statistics, controlling for FF5 + UMD and the frozen governed portfolio:

| Signal | Research | Validation | Reused holdout |
|---|---:|---:|---:|
| iv_spread | 4.83 | 0.40 | 0.43 |
| iv_skew | 4.02 | −1.43 | 3.90 |

| Portfolio (IR) | Validation | Reused holdout |
|---|---:|---:|
| Governed equity (frozen) | 1.04 | 0.48 |
| Governed + iv_skew + iv_spread, equal weight | 0.70 | 0.82 |

## What this extension shows

1. Passing every multiple-testing correction is necessary, not sufficient. A pre-specified timing
   variant flagged both admitted signals before out-of-sample data was examined.
2. Cost accounting can reverse a conclusion. v1 attributed the failure to costs; with costs
   counted correctly, the failure comes from decay and instability. The erratum and both versions
   are kept.
3. The natural next study is a weekly rebalance on daily OptionMetrics and CRSP data, with
   measured costs and its own untouched holdout.

Files: [research_joint_verdict.csv](research_joint_verdict.csv) ·
[option_signals_by_period.csv](option_signals_by_period.csv) · [combination.csv](combination.csv)
