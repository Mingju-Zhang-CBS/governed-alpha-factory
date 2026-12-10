# Pre-registration: one-shot evaluation on unseen 2025 data

Committed and tagged `fresh-2025-freeze` **before any 2025 stock-level data was downloaded**. Before
this commit, only table metadata was queried (the latest available date per WRDS table). No 2025
return, fundamental, estimate, option or spread row has been read. The public Fama-French file in
`data-public/` already contained 2025 factor returns, which say nothing about these portfolios.

## Why

The 2021–2024 window has been used three times (main holdout, options, ML), and its verdicts
disagree with validation. 2025 is the only period that no decision in this repository has seen.

## What is frozen (nothing below may change after the tag)

| Object | Frozen as | Source |
|---|---|---|
| Equity portfolios | `governed`, `naive`, `kitchen_sink` members and weights | `reports/frozen_selection.json` (tag `holdout-freeze`) |
| Options combination | governed member + admitted option signals (`iv_spread`, `iv_skew`), equal weights scaled on research | `reports/options/summary.json` |
| ML models | `ew_composite`, `ridge_a1000`, `gbm_l63_t100`; GBM is the validation-selected model | `reports/ml/summary.json` |
| ML refit rule | the 2025 model is trained on formation dates 2000-01 to 2024-11, which is the existing annual walk-forward rule | `gaf/ml.py` |
| Signals, universe, costs, timing | unchanged code and `configs/study.toml`; only the sample end moves to 2025-12-31 in memory | `gaf/` |

`gaf/fresh2025.py` refuses to run unless the three frozen files match their content at the tag.

## Evaluation window

Formation month-ends 2024-12 to 2025-11, so returns are earned January–December 2025: **12 months**.
Option-dependent portfolios cover only January–September 2025. OptionMetrics on WRDS ends 2025-08-29,
and that is not extended later. In the ML models, missing option features are set to neutral (0), as
the existing rule already does for any missing feature.

## Data (pulled after the tag)

| Source | 2025 extension | Rule fixed now |
|---|---|---|
| CRSP | `crsp.msf_v2` (CIZ format), 2024–2025 | The legacy monthly file ends 2024-12, so 2025 rows come from CIZ. Mapping: `mthret`, `mthretx`, `mthprc`, `shrout`, `mthvol`, `mthcumfacshr`, `siccd`. Common shares: `sharetype = 'NS'`, `securitytype = 'EQTY'`, `securitysubtype = 'COM'`, `usincflg = 'Y'`, `issuertype` in (`ACOR`, `CORP`). Exchanges: `primaryexch` N/A/Q mapped to 1/2/3. **The mapping is validated on 2024, where both formats exist, before 2025 is used.** Unit scales for shares and volume are set from the 2024 median ratio. A conditional-type or trading-status filter is added only if it raises the 2024 permno-month match rate. CIZ returns already include delisting returns, so no separate delisting adjustment is applied in 2025. |
| Compustat | annual rows with `datadate` 2025-01-01 to 2025-12-31 appended | Same 6-month visibility lag. |
| I/B/E/S | summary statistics with `statpers` in 2025 appended | Same. |
| OptionMetrics | `vsurfd2025` and `hvold2025` month-end rows | Same. |
| Links | CCM, I/B/E/S and OptionMetrics links re-pulled in full | Same date-valid rules. |
| Costs | `taqmsec.wrds_iid_2025`, monthly median effective spread per symbol | WRDS's TAQ–CRSP link ends 2024-12. A 2025 symbol (root + suffix) takes the PERMNO from its last 2024 link row. Unlinked stock-months use the existing imputation model (fit 2003–2005). |

**Reproduction check.** With the refreshed links, the 2021–2024 frozen-portfolio IRs must reproduce
the published numbers within ±0.05. If they do not, the run stops, the discrepancy is reported, and
2025 is still evaluated, but with the old link files for history.

## Tests (12 months; all point estimates reported whatever their sign)

| # | Comparison | Cost model | Why |
|---|---|---|---|
| F1 | governed − naive and governed − kitchen sink, paired monthly differences | flat 10 bp (headline convention) | The main study's primary hypothesis |
| F2 | GBM − governed | measured | Do the validation and reused-holdout windows disagree because of the period or the model? |
| F3 | GBM − EW composite | measured | The ML primary |
| F4 | governed + options − governed, January–September | measured | The options extension |

Each comparison is reported as the mean monthly difference, its t-statistic (12 observations, plain
standard error) and each portfolio's IR. Flat and measured versions of every row are both reported.

**Power, stated in advance:** with 12 months the standard error of an annualized IR is about 1.0, so
only an IR difference above about 2 would be significant at 5%. **No test is expected to be
significant.** The pre-specified reading is directional. A comparison *agrees with* a window when
its sign matches that window's sign. Each comparison is reported against both validation 2016–2020
and the reused holdout 2021–2024.

**Not estimated in 2025 alone:** spanning alphas need 7 regressors (FF5 + UMD + governed), and 12
observations cannot support them. A pooled 2021–2025 (60-month) spanning regression is reported as
descriptive. It is not a test, because 48 of its months were used before.

## Ledger and reporting

Each frozen portfolio's 2025 result is recorded in the trial ledger with `period = "fresh_2025"`.
These are evaluations of existing trials, not new trials. `reports/fresh2025/REPORT_FRESH2025.md`
reports every number above, the CIZ mapping validation, the link-reproduction check and any
deviation from this document, whatever the outcome. The evaluation is run once. A code fix after
the tag is listed as a deviation with its diff, and a re-run is allowed only for a crash or a
documented bug, never because of a result.
