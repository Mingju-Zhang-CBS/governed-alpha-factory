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
