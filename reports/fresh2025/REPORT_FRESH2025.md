# One-shot evaluation on unseen 2025 data

[Pre-registered](../../docs/PREREGISTRATION_FRESH2025.md) and tagged `fresh-2025-freeze` (commit c28f628)
before any 2025 stock-level row was downloaded. The evaluation was then run once. Every number
below is net of costs over the 12 return months January–December 2025.

## Result

**Every frozen portfolio lost money in 2025.** The equity portfolios fell 16–19% and the
17-signal ML combinations fell 4–6%. No pre-registered comparison is significant. Twelve months
were expected to be too few, and they were.

| Portfolio (measured costs) | Net return | IR | Max drawdown |
|---|---:|---:|---:|
| Governed (gross profitability only) | −15.8% | −1.12 | −22.6% |
| Naive (GP + asset growth) | −19.4% | −1.52 | −22.2% |
| Kitchen sink (6 factors) | −19.7% | −1.57 | −20.3% |
| LightGBM, 17 signals (validation-selected) | −3.9% | −0.57 | −11.4% |
| Ridge, 17 signals | −3.9% | −0.63 | −10.7% |
| EW composite, 17 signals | −6.1% | −1.66 | −7.5% |
| Governed + options (Jan–Sep only) | −1.0% | −0.17 | −4.9% |

Net returns are annualized means (12 × the monthly mean). Flat 10 bp costs give the same ordering;
the governed IR is −1.06. [All portfolios](portfolios_2025.csv) · [monthly returns](monthly_net_returns_2025.csv)

![Cumulative 2025 net returns](fresh_2025_cumulative.png)

## Pre-registered comparisons

| Test | Comparison (measured) | 2025 difference, ann. | t (12 mo) | Same sign as 2016–20? | Same sign as 2021–24? |
|---|---|---:|---:|:-:|:-:|
| F1a | governed − naive | +3.6% | 1.01 | yes | no |
| F1b | governed − kitchen sink | +3.9% | 0.72 | yes | no |
| F2 | GBM − governed | +11.9% | 1.23 | no | yes |
| F3 | GBM − EW composite | +2.2% | 0.56 | yes | yes |
| F4 | governed + options − governed (9 mo) | +8.0% | 0.80 | no | yes |

[Full table, flat and measured](preregistered_comparisons.csv). Flat-cost ML history exists only
under measured costs, so flat F2/F3 agreement is not defined.

**Reading, as pre-specified (directional only):**

- **Governance (F1):** the governed portfolio lost less than the portfolios that admitted more
  factors. That agrees with validation, not with the 2021–2024 holdout. Over the three out-of-sample
  windows the sign goes +, −, +. The evidence that governance improves a *combined* portfolio
  remains inconclusive.
- **ML vs governed (F2):** GBM lost far less than the single-factor portfolio. That agrees with the
  reused holdout, not with validation. Pooled over 2021–2025 (60 months, descriptive because 48 of
  them were used before), GBM's net IR is 0.67 against the governed portfolio's 0.01. Its alpha
  against FF5 + UMD + governed has t = 0.76.
- **ML vs fitting-free composite (F3):** the only comparison whose sign agrees in all three
  windows. The gap is small, +1.5 to +2.2% a year, and never significant. The learned weights help a
  little, consistently. The signal pool itself is what carried the 2025 loss.
- **Options (F4):** adding the two option signals reduced the loss through September. The sign
  agrees with the reused holdout and disagrees with validation.

Rank IC still separates the models: the 2025 mean is 0.034 for GBM, 0.025 for ridge and −0.026 for
the EW composite. GBM's positive IC did not cover 77% monthly turnover and a falling profitability
premium.

## Why the governed portfolio lost (post-hoc, not pre-registered)

The public Fama-French file shows the profitability factor RMW falling 13.1% in 2025 (sum of
monthly returns). The governed portfolio's 2025 returns correlate 0.72 with RMW. Its 2016–2024
RMW beta (0.58) accounts for about −7.6 points of its −15.8% loss. The rest is underperformance
beyond the factor. This repeats the main study's holdout finding that gross profitability's
premium is largely RMW exposure, now in the losing direction. Every frozen portfolio correlates
0.67–0.75 with RMW in 2025, GBM included, so the signal pool as a whole leans on profitability.
[posthoc_rmw.json](posthoc_rmw.json)

## Data checks (all pass)

| Check | Result |
|---|---|
| CIZ vs legacy CRSP, 2024 overlap | 99.8% of legacy permno-months found. Return correlation 0.9997, median absolute difference 0, 99% within 8 bp. Filter variant: common shares + active trading status, chosen by 2024 F1 as pre-registered. Volume rescaled ×0.01 (from shares to hundreds of shares), shares outstanding unchanged. |
| Reproduction, 2021–2024 frozen IRs (flat) | 0.4789 / 0.7547 / 0.7961, identical to the published values |
| Links | Refreshed OptionMetrics link identical to the published one |
| Costs | 93% of 2025 universe stock-months have measured spreads. 55% of all IID symbol-months link through the last 2024 TAQ link, and the unlinked ones are mostly outside the universe. Median half-spread 5.7 bp. |
| Options | 84–85% universe coverage January–August; none afterwards (OptionMetrics ends 2025-08-29) |

## Deviations from the pre-registration

1. One documented bug fix after the first run. In the first run, flat-cost ML "history" was the
   2024 warm-up year only, which made the flat F2/F3 sign agreement meaningless. These are now
   reported as undefined. A second fix stops the trial ledger from double-recording on a re-run. The
   re-run read the cached portfolio returns, and no 2025 return changed.
2. The CIZ "match rate" rule was implemented as the F1 score of 2024 permno-month overlap.

The trial ledger records 14 `fresh_2025` evaluations (7 portfolios × 2 cost models). These evaluate
existing trials; no new trial was added.
