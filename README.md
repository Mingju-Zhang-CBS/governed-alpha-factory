# Governed Alpha Factory

**Question:** When a research process can generate many equity signals cheaply, which ones deserve belief?

This study evaluates published cross-sectional equity factors on a point-in-time CRSP / Compustat /
I/B/E/S monthly panel (2000–2024, top 3,000 U.S. common stocks), records **every** trial in an
append-only ledger, and judges significance against the number of trials using Harvey-Liu-Zhu,
Benjamini-Yekutieli FDR, Romano-Wolf step-down and the Deflated Sharpe Ratio. Combination weights are
chosen on validation data, and a holdout from 2021 onward is opened once (see [docs/HOLDOUT.md](docs/HOLDOUT.md)).

> Status: work in progress. Research-period evaluation is implemented; validation, combination and
> holdout stages are next. See [CLEAN_ROOM.md](CLEAN_ROOM.md) and [docs/DATA_RIGHTS.md](docs/DATA_RIGHTS.md).

```
python -m pip install -e .[test]
python -m pytest                 # includes a future-data corruption (look-ahead) test
python -m gaf --demo             # synthetic: 2 planted effects, 9 nulls
python -m gaf --data private-data   # requires your own WRDS extracts (docs/wrds_sql/)
```
