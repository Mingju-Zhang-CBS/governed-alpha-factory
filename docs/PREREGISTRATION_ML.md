# Pre-registration: machine-learning signal combination (extension 3)

Committed before any model was trained. Earlier rules, frozen selections and cost conventions are
unchanged.

## Question

Does a learned stock-level combination of the 17 signals (13 equity factors and 4 option
primaries) beat a fitting-free equal-weight composite out of sample, net of measured costs? Does it add
value beyond FF5 + UMD and the frozen governed portfolio?

## Features, target and timing

- **Features:** each of the 17 signals, signed by its literature hypothesis and converted at every
  formation date t to a cross-sectional percentile rank minus 0.5. Missing values are set to 0
  (neutral). Universe: the top-3,000 universe.
- **Target:** the cross-sectional percentile rank of the next-month return minus 0.5.
- **Walk-forward training:** models are refit once a year. Predictions for formation months in year Y
  use a model trained on formation dates from 2000-01 through November of Y−1. The one-month gap
  ensures every training label was realized before the first prediction of year Y. The first
  prediction year is 2005.

## Models

| Model | Fitting | Configurations (each one is a recorded trial) |
|---|---|---|
| `ew_composite` | none: mean of the 17 signed ranks | 1 |
| `ridge` | linear, standardized features | alpha ∈ {1, 10, 100, 1000} |
| `gbm` | LightGBM regression, min_child_samples = 1000, feature/bagging fraction 0.8, learning rate 0.05, fixed seed | (num_leaves, n_estimators) ∈ {15, 63} × {100, 300} |

**Hyperparameters** are chosen once, using walk-forward predictions for 2005–2015 only (the research
period): the highest mean monthly rank IC. They are then frozen for every later year.

## Portfolios and evaluation

Predictions are turned into portfolios exactly like single factors: industry-neutral rank weights,
unit gross, monthly, net of **measured** stock-level costs (flat 10 bp reported alongside).
Periods: research walk-forward 2005–2015; validation 2016–2020; 2021–2024 as a **reused holdout
(third use of the period)**.

## Tests

1. **Primary:** validation net IR of `gbm` vs `ew_composite`.
2. **Model choice:** the model with the highest validation net IR is the selected ML combination.
   Its reused-holdout result is reported as a single number.
3. **Incremental value:** alpha t-statistic of each model's portfolio on FF5 + UMD plus the frozen
   governed portfolio (Newey-West, 6 lags), in validation and the reused holdout.
4. **Interpretability:** ridge coefficients and LightGBM gain importance, averaged over the annual
   refits.

The trial ledger grows by 9 (1 + 4 + 4). All outcomes are reported, including ML not beating
the composite. An untouched evaluation needs data after 2024. That is listed as future work, not
substituted here.
