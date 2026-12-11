# Holdout protocol

1. The study design in `configs/study.toml` is frozen before any factor is evaluated.
2. Research (to 2015-12) admits factors; validation (2016-01 to 2020-12) selects and weights them.
3. Before the holdout is opened, the selected set and weights are written to
   `reports/frozen_selection.json`, committed, and tagged `holdout-freeze`.
4. The holdout (2021-01 onward) is first evaluated by `python -m gaf --data private-data --stage holdout`.
   The code refuses to run unless the frozen file exists and matches its committed hash.
5. Whatever the holdout shows is reported, including failure.

## Second freeze: 2025

After the 2021–2024 holdout had been reused by two extensions, a second freeze was tagged
(`fresh-2025-freeze`, [pre-registration](PREREGISTRATION_FRESH2025.md)) before any 2025 stock-level
data was downloaded. `python -m gaf.fresh2025` refuses to run unless the frozen selection, the options
summary and the ML summary match their tagged content. It was run once; see
[the 2025 report](../reports/fresh2025/REPORT_FRESH2025.md).