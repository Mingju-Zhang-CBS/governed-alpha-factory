# Governed Alpha Factory

**Can statistical screening improve an out-of-sample equity portfolio?**

I compare three factor admission rules on 13 published signals in a monthly, point-in-time panel of the largest 3,000 eligible U.S. stocks. Gross profitability passed all four statistical screens. The governed portfolio led in validation and ranked third in the frozen holdout.

**Evidence.** Licensed CRSP, Compustat and I/B/E/S inputs with public portfolio-level aggregates. A separate synthetic demo runs without WRDS.

[Corrected results](reports/REPORT.md) · [Methods](docs/METHODS.md) · [Cost erratum](reports/costs/REPORT_COSTS.md) · [Reproduce](#reproduce-the-study) · [Research directory](https://github.com/Mingju-Zhang-CBS/Quant)

## Read the recorded result first

Annualized IR after the corrected flat 10 bp half-spread. Portfolio definitions and weights come from the original frozen selection.

| Window | Governed | Naive | Kitchen sink |
| --- | ---: | ---: | ---: |
| Validation, 2016–2020 | 1.04 | 0.68 | 0.45 |
| Frozen holdout, 2021–2024 | 0.48 | 0.75 | 0.80 |
| Separately frozen 2025 test | −1.06 | −1.44 | −1.45 |

- **Factor admission.** Four of 13 factors passed the unadjusted test in 2000–2015. Gross profitability alone passed Harvey–Liu–Zhu, Benjamini–Yekutieli, Romano–Wolf and the Deflated Sharpe screen. Its research *t*-statistic was 3.73.
- **Portfolio comparison.** The 48-month holdout gave little power to distinguish the rules. Paired differences against naive and kitchen sink had *t*-statistics of −0.74 and −0.76. Gross profitability's holdout alpha had *t* = 0.18 after Fama–French five factors and momentum.
- **Cost correction.** The original engine charged two half-spreads per traded dollar. The [restated report](reports/REPORT.md) and [corrected data tables](reports/costs/frozen_portfolios_recosted.csv) apply one half-spread to the frozen portfolios. The original stage CSVs remain the release record.

![Net portfolio curves for the three admission rules](reports/holdout/combined_portfolios.png)

[Pre-registration](docs/PREREGISTRATION.md) · [Freeze and holdout protocol](docs/HOLDOUT.md) · [2025 report](reports/fresh2025/REPORT_FRESH2025.md) · [Discussion](docs/DISCUSSION.md)

## Complete workflow

![Workflow](assets/workflow.svg)

1. Build a monthly point-in-time panel using feature inputs available by month-end. Keep the next-month return in a separate outcome column.
2. Compute 13 literature-signed factors; no sign is fitted to data.
3. Evaluate industry-neutral long-short portfolios net of costs; record every trial.
4. Judge research-period significance against the number of trials.
5. Admit factors under three rules, combine them with three methods, and select a method on validation.
6. Freeze the selection, tag the commit and open the holdout once.

## Reproduce the study

Use **Python 3.12** in a fresh environment. Start with the synthetic experiment.

```bash
python -m pip install -e ".[test,ml]"
python -m pytest
python -m gaf --demo --output local-runs/demo
```

The licensed workflow needs your own WRDS extracts in `private-data/` and public Ken French inputs in `data-public/`. [Extract queries](docs/wrds_sql) · [Data rights](docs/DATA_RIGHTS.md)

```bash
python -m gaf --data private-data --output local-runs/real-research
python -m gaf --data private-data --stage holdout
```

The research output path above is the input expected by the validation stage. The holdout command verifies the committed selection against the tag. A separate validation rerun uses `python -m gaf --data private-data --stage validation` and writes a new selection, so run it in a separate working copy when inspecting the published freeze. [Freeze details](docs/HOLDOUT.md)

### Licensed extensions

```bash
python -m gaf.data.pull_optionm --user YOUR_WRDS_LOGIN
python -m gaf --data private-data --extension options
python -m gaf.data.pull_costs --user YOUR_WRDS_LOGIN
python -m gaf.cost_study --data private-data
python -m gaf.ml_study --data private-data
```

`python -m gaf.report` generates the report figure and post-hoc diagnostics from saved outputs. [Tests and synthetic demo runs](https://github.com/Mingju-Zhang-CBS/governed-alpha-factory/actions/workflows/checks.yml)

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
portfolio. The two out-of-sample windows disagree, so a frozen 2025 test followed. [ML report](reports/ml/REPORT_ML.md)

## Extension 4: one-shot test on unseen 2025 data

Every model, weight and selection was [frozen and tagged](docs/PREREGISTRATION_FRESH2025.md) before any
2025 row was downloaded. 2025 CRSP comes from the new CIZ format, validated row by row on the 2024
overlap. **Every frozen portfolio lost money.** The equity portfolios fell 16–19% net, and the ML
combinations fell 4–6%, as the profitability premium reversed (RMW −13%). The governed portfolio
lost less than naive and kitchen sink, which agrees with validation, not with 2021–2024. GBM lost
less than governed, which agrees with 2021–2024, not with validation. GBM beat the fitting-free
composite in all three out-of-sample windows, by about 2% a year, never significantly. The pre-registered comparisons remained inconclusive over the 12-month window.
[2025 report](reports/fresh2025/REPORT_FRESH2025.md)

![Frozen portfolios in 2025](reports/fresh2025/fresh_2025_cumulative.png)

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
| Research protocol | Pre-registration, two tagged freezes, hash-checked holdout gates, trial ledger ([reports](reports)) |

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
