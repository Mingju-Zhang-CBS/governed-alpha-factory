# Holdout protocol

1. The study design in `configs/study.toml` is frozen before any factor is evaluated.
2. Research (to 2015-12) admits factors; validation (2016-01 to 2020-12) selects and weights them.
3. Before the holdout is opened, the selected set and weights are written to
   `reports/frozen_selection.json`, committed, and tagged `holdout-freeze`.
4. The holdout (2021-01 onward) is evaluated once by `python -m gaf --holdout`.
   The code refuses to run unless the frozen file exists and matches its committed hash.
5. Whatever the holdout shows is reported, including failure.
