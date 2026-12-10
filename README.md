![Governed Alpha Factory — Which equity signals deserve belief](assets/header.svg)

[![Tests and synthetic demo](https://github.com/Mingju-Zhang-CBS/governed-alpha-factory/actions/workflows/checks.yml/badge.svg)](https://github.com/Mingju-Zhang-CBS/governed-alpha-factory/actions/workflows/checks.yml)

[Research Studio](https://github.com/Mingju-Zhang-CBS) · [Research map](https://github.com/Mingju-Zhang-CBS/Quant)

# Governed Alpha Factory

**Question:** When many equity signals can be tested cheaply, which deserve belief, and does
enforcing that belief improve an out-of-sample portfolio?

I evaluate 13 published cross-sectional factors on a point-in-time CRSP / Compustat / I/B/E/S
panel (U.S. top 3,000, 2000–2024). Every trial goes into an append-only ledger, and significance
is judged against the trial count (Harvey-Liu-Zhu, Benjamini-Yekutieli, Romano-Wolf, Deflated
Sharpe). Three admission rules are compared under rules [pre-registered](docs/PREREGISTRATION.md)
before validation. The holdout was opened once, after a [git-tagged freeze](docs/HOLDOUT.md).

[Results](reports/REPORT.md) · [Methods](docs/METHODS.md) · [Discussion](docs/DISCUSSION.md) · [Provenance](docs/PROVENANCE.md) · [Data rights](docs/DATA_RIGHTS.md)

## Read the recorded result first

> **Erratum (2026-12-09):** the first release double-counted flat transaction costs. All numbers here
> use corrected costs; the [cost report](reports/costs/REPORT_COSTS.md) lists every change. The frozen
> selection and holdout tag are unchanged, and no conclusion reverses.

| Stage | Window | Outcome (net of 10 bp half-spread) |
|---|---|---|
| Research | 2000–2015 | 13 trials, 4 single-test passes, **1 survivor of every correction**: gross profitability, t = 3.73, FF5+UMD alpha t = 4.45 |
| Validation | 2016–2020 | Governed set leads: IR 1.04 vs 0.68 naive and 0.45 kitchen sink. The rejected asset-growth factor turns negative (t = −1.49) |
| Holdout | 2021–2024, 48 months | Governed 0.48, naive 0.75, kitchen sink 0.80. **Primary hypothesis not supported** |

**Research judgment:** the multiple-testing layer did its narrow job: it rejected the factor that
later reversed and kept the one that stayed positive. Its benefit for a combined portfolio is
not demonstrated. The paired holdout differences have |t| < 0.8, and an IR of about 1.0 would be
needed for t = 2 over 48 months. The surviving factor's holdout alpha against FF5+UMD is ≈ 0
(t = 0.18), consistent with its premium being absorbed by the profitability factor.

![Combined portfolios by admission rule](reports/holdout/combined_portfolios.png)

## Extension 1: option-implied signals

[Pre-registered](docs/PREREGISTRATION_OPTIONS.md) before any OptionMetrics data was downloaded and judged
jointly with the equity factors (N = 17). The call-put IV spread (net research t = 6.60) and IV skew
(t = 4.23) pass every correction. Both fail the pre-specified one-month-lag timing check and are
unstable out of sample: adding them moves IR from 1.04 to 0.70 in validation and from 0.48 to 0.82
in the reused holdout. The information is short-lived, so the next test is a faster rebalance.
[Options report](reports/options/REPORT_OPTIONS.md)

## Extension 2: measured transaction costs

[Pre-registered](docs/PREREGISTRATION_COSTS.md) stock-level half-spreads from WRDS Intraday Indicators
(94% of universe stock-months measured from 2003) replace the flat 10 bp. Slow factors barely move,
and short-term reversal loses most of its net return (IR 0.36 → 0.09). Option signals trade
large, liquid names and get cheaper. Under measured costs, gross profitability's Deflated Sharpe
drops to 0.943, so admission at the margin depends on the cost model. Building this extension
exposed the cost double-count corrected above. [Cost report and erratum](reports/costs/REPORT_COSTS.md)

## Extension 3: machine-learning combination

[Pre-registered](docs/PREREGISTRATION_ML.md) walk-forward models (annual refits, one-month label gap)
combine all 17 signals at the stock level, net of measured costs. LightGBM is the most accurate model
(rank IC 0.048 research, 0.050 validation) and is selected on validation, but every combination
loses money net in 2016–2020, when the single-factor governed portfolio earns IR 0.99. In the reused
holdout GBM earns IR 1.05 against 0.43, with no significant alpha beyond FF5 + UMD and the governed
portfolio. The two out-of-sample windows disagree, which is why the next step is a frozen evaluation
on post-2024 data. [ML report](reports/ml/REPORT_ML.md)

## Skills demonstrated

| Capability | Inspectable evidence |
|---|---|
| Point-in-time data engineering | Delisting returns, date-valid CCM and I/B/E/S links, reporting lags ([panel.py](gaf/data/panel.py), [wrds_sql](docs/wrds_sql)) |
| Look-ahead protection | Corrupting every post-cutoff input leaves all earlier signals bit-identical ([tests](tests/test_pipeline.py)) |
| Multiple-testing inference | Deflated Sharpe, Romano-Wolf block bootstrap, BY-FDR, HLZ ([governance.py](gaf/governance.py)) |
| Cross-asset signals | OptionMetrics implied-volatility surface, timing robustness, incremental spanning ([extensions.py](gaf/extensions.py)) |
| Transaction costs | Stock-level effective spreads, imputation model, break-even costs ([costs.py](gaf/costs.py), [cost_study.py](gaf/cost_study.py)) |
| Machine learning | Walk-forward ridge and LightGBM with label-gap purging, research-only tuning, importance ([ml.py](gaf/ml.py)) |
| Factor evaluation | Industry neutralization, turnover-based costs, Newey-West spanning regressions ([engine.py](gaf/engine.py)) |
| Portfolio construction | Correlation-capped admission, shrinkage mean-variance, volatility targeting ([stages.py](gaf/stages.py)) |
| Research protocol | Pre-registration, tagged freeze, hash-checked holdout gate, trial ledger ([reports](reports)) |

## Complete workflow

![Workflow](assets/workflow.svg)

1. Build a monthly point-in-time panel; every column on row (stock, t) is known at the close of t.
2. Compute 13 literature-signed factors; no sign is fitted to data.
3. Evaluate industry-neutral long-short portfolios net of costs; record every trial.
4. Judge research-period significance against the number of trials.
5. Admit factors under three rules, combine them with three methods, and select a method on validation.
6. Freeze the selection, tag the commit and open the holdout once.

## Reproduce the study

Use **Python 3.12**:

```text
python -m pip install -e .[test,ml]
python -m pytest                                     # synthetic only; includes the look-ahead test
python -m gaf --demo                                 # synthetic market: 2 planted effects, 9 nulls
```

The real-data stages need your own WRDS extracts in `private-data/` ([queries](docs/wrds_sql)) and
the public Ken French factor files in `data-public/`:

```text
python -m gaf --data private-data                    # research stage and trial ledger
python -m gaf --data private-data --stage validation # writes reports/frozen_selection.json
python -m gaf --data private-data --stage holdout    # refuses unless the freeze matches the tag
python -m gaf.report                                 # figure and post-hoc diagnostics
python -m gaf.data.pull_optionm --user YOU           # month-end OptionMetrics extracts (your WRDS login)
python -m gaf --data private-data --extension options
python -m gaf.data.pull_costs --user YOU             # monthly effective spreads (your WRDS login)
python -m gaf.cost_study --data private-data
python -m gaf.ml_study --data private-data
```

## Repository layout

```text
gaf/            panel construction, factors, engine, governance, stages, report
configs/        frozen study design (sample, splits, governance, costs)
docs/           methods, pre-registration, holdout protocol, provenance, data rights, extract SQL
reports/        research verdict, validation and holdout aggregates, trial ledger, figure, REPORT.md
tests/          look-ahead corruption, neutrality, multiple-testing and combination tests
```

## Data and provenance

CRSP, Compustat and I/B/E/S data are licensed through WRDS and are never committed. Only
portfolio-level aggregates are published. The code was written independently for this portfolio
from published research, with AI assistance ([PROVENANCE](docs/PROVENANCE.md),
[CLEAN_ROOM](CLEAN_ROOM.md)).

Related: [Agentic Quant Research](https://github.com/Mingju-Zhang-CBS/agentic-quant-research) is the
synthetic precursor of this workflow.
