# Governed Alpha Factory

**Question:** When many equity signals can be tested cheaply, which deserve belief, and does
enforcing that belief improve an out-of-sample portfolio?

I evaluate 13 published cross-sectional factors on a point-in-time CRSP / Compustat / I/B/E/S
panel (U.S. top 3,000, 2000–2024). Every trial goes into an append-only ledger, and each factor is
judged with Harvey-Liu-Zhu, Benjamini-Yekutieli FDR, Romano-Wolf step-down and the Deflated
Sharpe Ratio. Three admission rules (governed, naive t > 1.96, kitchen sink) are then compared out of
sample under rules [pre-registered](docs/PREREGISTRATION.md) and committed before validation. The holdout
was opened once, after a [tagged freeze](docs/HOLDOUT.md).

## Read the result first

- **Research (2000–2015):** 13 trials, 2 single-test passes, **1 survivor of every correction**:
  gross profitability, t = 3.58, FF5+UMD alpha t = 4.15.
- **Validation (2016–2020):** the governed set leads (IR 1.01 vs 0.62 naive, 0.29 kitchen sink). The
  factor governance rejected, asset growth, reverses sign.
- **Holdout (2021–2024, 48 months):** governed IR 0.44, naive 0.69, kitchen sink 0.66.
  **The primary hypothesis is not supported.** The paired differences have |t| < 0.7, and an IR of
  about 1.0 would be needed for t = 2. The holdout cannot rank the rules.
- The surviving factor's holdout alpha against FF5+UMD is ≈ 0: its premium now sits in the
  profitability factor.

![Combined portfolios by admission rule](reports/holdout/combined_portfolios.png)

Full analysis, tables and limitations: **[reports/REPORT.md](reports/REPORT.md)**.

## Skills demonstrated

| Capability | Where to look |
|---|---|
| Point-in-time data engineering: delisting returns, CCM and I/B/E/S date-valid links, reporting lags | [gaf/data/panel.py](gaf/data/panel.py), [docs/wrds_sql](docs/wrds_sql) |
| Look-ahead protection: corrupting all post-cutoff inputs leaves every earlier signal unchanged | [tests/test_pipeline.py](tests/test_pipeline.py) |
| Multiple-testing inference: DSR, Romano-Wolf block bootstrap, BY-FDR, HLZ | [gaf/governance.py](gaf/governance.py) |
| Factor evaluation: industry neutralization, turnover-based costs, Newey-West spanning regressions | [gaf/engine.py](gaf/engine.py) |
| Portfolio construction: correlation-capped admission, shrinkage mean-variance, volatility targeting | [gaf/stages.py](gaf/stages.py) |
| Research protocol: pre-registration, git-tagged freeze, hash-checked holdout gate, negative results kept | [docs](docs), git tags |

## Run it

```
python -m pip install -e .[test]
python -m pytest                                    # 6 tests, synthetic data only
python -m gaf --demo                                # synthetic market: 2 planted effects, 9 nulls
python -m gaf --data private-data                   # research stage (needs your own WRDS extracts)
python -m gaf --data private-data --stage validation
python -m gaf --data private-data --stage holdout   # refuses unless the freeze matches the tag
python -m gaf.report
```

## Data and provenance

WRDS extracts (CRSP monthly stock file, Compustat annual, CCM link, I/B/E/S unadjusted summary,
I/B/E/S-CRSP link) are licensed and never committed. Only portfolio-level aggregates are published
([DATA_RIGHTS](docs/DATA_RIGHTS.md)). Fama-French factors come from the public Ken French library.
This code was written independently for this portfolio from published research ([CLEAN_ROOM](CLEAN_ROOM.md)),
with AI assistance.

Related: [Agentic Quant Research](https://github.com/Mingju-Zhang-CBS/agentic-quant-research) is the
synthetic precursor of this workflow. [Research directory](https://github.com/Mingju-Zhang-CBS/Quant).
