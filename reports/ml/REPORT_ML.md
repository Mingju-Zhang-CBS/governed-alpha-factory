# Extension 3: machine-learning combination of 17 signals

Evidence label: **licensed-aggregate**. Rules: [PREREGISTRATION_ML.md](../../docs/PREREGISTRATION_ML.md),
committed before any model was trained. Features are the 13 equity and 4 option signals as signed
cross-sectional ranks. The target is the next-month return rank. Models are refit annually on an expanding
window with a one-month label gap. Portfolios are industry-neutral and net of **measured** stock-level costs.

## Result in one paragraph

LightGBM learns the most from the signals. Its walk-forward rank IC is 0.048 in research, 0.050 in
validation and 0.095 in the reused holdout. In research, ridge reaches 0.040 and the equal-weight
composite 0.026. It was the model
selected on validation, and the pre-registered primary comparison favours it (validation net IR
−0.01 vs −0.57 for the composite). But every combination lost money net in 2016–2020, a period when
the frozen single-factor governed portfolio earned IR 0.99. In the reused holdout the order flips:
GBM net IR 1.05 (t = 2.11) against 0.43 for the governed portfolio, while its alpha beyond FF5 + UMD
and the governed portfolio is not significant (t = 1.03). **Learning improved prediction accuracy.
It did not deliver stable net value, and the two out-of-sample windows disagree on which approach is
better.**

## 1. Hyperparameters (research walk-forward 2005–2015 only; 8 recorded trials)

| Configuration | Mean rank IC | IC t |
|---|---:|---:|
| ridge, alpha 1 / 10 / 100 / 1000 | 0.0424 (identical to 4 d.p.) | 5.05 |
| gbm, 15 leaves, 100 / 300 trees | 0.0478 / 0.0485 | 6.83 / 7.43 |
| **gbm, 63 leaves, 100 trees (chosen)** | **0.0493** | 7.71 |
| gbm, 63 leaves, 300 trees | 0.0469 | 8.31 |

Ridge is insensitive to alpha because the features are ranks on a common scale and each refit has
roughly 0.2–0.8 million training rows. The shrinkage that matters comes from the rank transform itself.

## 2. Results by period (net of measured costs)

| Model | Period | Net IR | t | Net IR at flat 10 bp | Gross IR | Turnover | Mean IC | Incremental alpha t |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| ew_composite | research | 0.76 | 2.51 | 0.93 | 1.25 | 84% | 0.026 | 4.45 |
| ridge | research | 0.68 | 2.25 | 0.88 | 1.14 | 75% | 0.040 | 2.76 |
| gbm | research | 1.08 | 3.58 | 1.49 | 1.87 | 87% | 0.048 | 2.74 |
| ew_composite | validation | −0.57 | −1.27 | −0.44 | −0.15 | 84% | 0.001 | 1.85 |
| ridge | validation | −0.12 | −0.26 | 0.05 | 0.27 | 77% | 0.036 | 1.70 |
| **gbm** | validation | **−0.01** | −0.03 | 0.30 | 0.58 | 89% | 0.050 | 1.36 |
| ew_composite | reused holdout | 0.82 | 1.65 | 0.89 | 1.06 | 82% | 0.050 | 2.37 |
| ridge | reused holdout | 0.85 | 1.70 | 0.93 | 1.08 | 72% | 0.087 | 0.36 |
| **gbm** | reused holdout | **1.05** | 2.11 | 1.20 | 1.38 | 82% | 0.095 | 1.03 |

Research-period figures are walk-forward out-of-sample predictions. The same window was used to
choose hyperparameters, so they are mildly optimistic.

![ML out of sample](ml_out_of_sample.png)

## 3. Post-hoc comparisons (not pre-registered)

Paired monthly differences, with ML portfolios scaled to 10% research-period volatility:

| Comparison | Validation t | Reused-holdout t |
|---|---:|---:|
| gbm − governed (frozen) | −1.64 | 2.05 |
| ew_composite − governed (frozen) | −3.04 | 1.18 |
| gbm − ew_composite | 1.57 | 0.75 |

## 4. What the models used

LightGBM gain importance, averaged over 20 annual refits, is spread across signals: low volatility
(0.11), reversal (0.09), gross profitability (0.09), low turnover (0.08) and momentum (0.07) lead.
The option signals carry less (0.02–0.05), consistent with their information being short-lived at
monthly frequency. See [importance_mean_over_refits.csv](importance_mean_over_refits.csv).

## What this extension shows

1. **Prediction accuracy and portfolio value are different targets.** GBM's validation IC (0.050)
   matched its research IC, yet turnover and costs left zero net return.
2. **Two out-of-sample windows can disagree.** 2016–2020 favours a single slow factor, and 2021–2024
   favours the learned combination. Reporting only one window would support either story.
3. **The decisive test needs data no one has seen.** This repository has now used 2021–2024 three
   times. The next step is a pre-registered evaluation on 2025 onward (CRSP's current CIZ format),
   with every model frozen as of this commit.

Files: [ml_models_by_period.csv](ml_models_by_period.csv) ·
[hyperparameter_search_research.csv](hyperparameter_search_research.csv) ·
[posthoc_paired_t.json](posthoc_paired_t.json) · [summary.json](summary.json)
