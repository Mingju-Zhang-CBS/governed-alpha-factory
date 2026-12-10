# Provenance and contribution boundaries

This is a new public-method implementation. Mingju Zhang selected the research question, data
sources and study design. Code, experiment design, tests and documentation were developed with AI
assistance. Recorded automated execution is evidence of program behavior. See also
[CLEAN_ROOM.md](../CLEAN_ROOM.md).

## Included work

The package source, tests, synthetic generator, WRDS extract definitions, reporting and documentation
were written for this portfolio. The factor definitions and statistical procedures come from the
published research cited in [METHODS.md](METHODS.md). No employer, course, competition or third-party
platform code, expressions, data fields, results or documents were imported.

## Not claimed

This repository does not claim new anomalies, live trading, capacity, client assets, production
deployment, or leaderboard performance. The holdout is historical: it was not observed in this
study before being opened, but it is not a prospective forecast. The negative primary result is
reported as found.

## Rights and data

The MIT license covers newly written code. CRSP, Compustat and I/B/E/S data are licensed through
WRDS and are not redistributed. Published statistics are portfolio-level aggregates
([DATA_RIGHTS.md](DATA_RIGHTS.md)). Reproduction requires the reader's own institutional access.
Fama-French factors are obtained by the user from the public Ken French data library.

## Research-record integrity

The git history is the audit trail: research stage → pre-registration → validation and freeze
(tag `holdout-freeze`) → holdout. On 2026-12-09, commit metadata (message trailer and author email)
was rewritten. File contents and commit timestamps are unchanged, and the tag message records the
original freeze commit.

## Errata

2026-12-09: flat transaction costs in the first release were double-counted (two half-spreads per
traded dollar). Found while building the measured-cost extension, fixed in `gaf/engine.py` with a
regression test, and documented in [reports/costs/REPORT_COSTS.md](../reports/costs/REPORT_COSTS.md).
Superseded option results are kept in `reports/options_v1_superseded/`.

## 2025 extension

Pulled 2026-12-10 by `gaf/data/pull_2025.py`, after tag `fresh-2025-freeze`. Sources: `crsp.msf_v2`
(CIZ; 2024 rows used only to validate the mapping), `comp.funda` and `ibes.statsumu_epsus` (2025 rows),
refreshed CCM, I/B/E/S and OptionMetrics links, `optionm.vsurfd2025` / `hvold2025` (ending
2025-08-29), and `taqmsec.wrds_iid_2025` aggregated per symbol-month and linked through the last
2024 TAQ–CRSP link row. Row-level files stay in `private-data/ext2025/` (git-ignored).
