# Pre-registration (committed before any validation-period statistic was computed)

Research-period results (2000-02 to 2015-12) are known; validation (2016-01 to 2020-12) and
holdout (2021-01 onward) statistics have not been computed. The rules below are fixed now.

## Experiment

Does governing factor admission by multiple-testing control produce a better out-of-sample
combined portfolio than conventional admission rules?

Three admission rules, applied to the **research-period** ledger only:

| Set | Rule | Admitted from research (known now) |
|---|---|---|
| `governed` | Romano-Wolf p < 0.05 **and** BY-FDR pass **and** DSR > 0.95 | gross_profitability |
| `naive` | single-test t > 1.96 | gross_profitability, asset_growth |
| `kitchen_sink` | all 13 factors, literature-signed | all |

Every factor keeps its literature sign; no sign is flipped on data. `size` is a control and is
excluded from all sets. For `naive` and `kitchen_sink`, a greedy correlation cap is applied in
order of research t-statistic: a factor enters only if its research-period return correlation with
every admitted factor is below 0.5 in absolute value.

## Combination methods (weights estimated on research data only)

- `ew`: equal weights on factor long-short returns.
- `ivol`: weights proportional to 1 / research-period volatility.
- `mvo_lw`: weights proportional to Sigma^-1 mu, Sigma shrunk toward its diagonal
  (Ledoit-Wolf style, intensity 0.5), mu = research-period mean; negative weights set to 0;
  falls back to `ivol` if all weights are non-positive.

All combined portfolios are scaled to 10% annualized volatility using research-period volatility.

## Selection on validation

For each set, the method with the highest validation-period net IR is chosen. Ties go to the
simpler method in the order `ew`, `ivol`, `mvo_lw`. The chosen set/method pairs are written to
`reports/frozen_selection.json` and committed with the tag `holdout-freeze`.

## Holdout

The holdout is evaluated once. Reported for each set: net IR, t-statistic, annualized return,
max drawdown, and FF5 + UMD alpha t-statistic (Newey-West, 6 lags). Primary hypothesis:
`governed` holdout IR > `kitchen_sink` holdout IR. Individual-factor holdout statistics are
reported for all 13 factors as secondary information. All outcomes are published, including
a failure of the primary hypothesis.
