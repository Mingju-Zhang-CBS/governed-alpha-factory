# Extension 2: stock-level transaction costs, and an erratum

Evidence label: **licensed-aggregate** (WRDS Intraday Indicators, CRSP). Rules:
[PREREGISTRATION_COSTS.md](../../docs/PREREGISTRATION_COSTS.md), committed before the spread data was
downloaded.

## Erratum: flat costs were double-counted

While building the stock-level cost model, I found that the original engine charged
`turnover × 2 × half-spread`. Turnover is already two-sided (Σ|Δw| over both legs), so every
traded dollar was charged two half-spreads. The "10 bp" results published earlier on 2026-12-09
therefore used an effective 20 bp per traded dollar. The engine now charges Σ|Δw| × half-spread, and
[a test](../../tests/test_pipeline.py) fixes the convention: flipping a unit-gross book costs
2 × half-spread.

**Protocol:** the frozen selection, its weights and the holdout tag are unchanged. All headline
numbers below and in the README are restated with corrected costs. The superseded option results are
kept in [options_v1_superseded](../options_v1_superseded).

| What changed | As published (double-counted) | Corrected flat 10 bp |
|---|---|---|
| Gross profitability, research t | 3.58 | 3.73 |
| Governed admission (N = 13) | gross profitability | gross profitability (unchanged) |
| Naive set (t > 1.96), had it been re-run | GP, asset growth | GP, asset growth, net issuance, low turnover |
| Governed / naive / kitchen-sink holdout IR | 0.44 / 0.69 / 0.66 | 0.48 / 0.75 / 0.80 |
| Primary hypothesis (governed > kitchen sink) | not supported | not supported |
| Option signals | "costs remove the edge" | information decays within the month (see options report) |

## Measured costs

The cost of a stock-month is half the monthly median dollar-weighted effective spread. From
September 2003 onward, 94% of universe stock-months have a measured value. Earlier months and
unmatched stocks are imputed from market cap, price and turnover, using a regression fitted on
2003–2005. The median half-spread in the universe falls from about 11–12 bp in 2001–2003 to 6–7 bp
after 2010.

| Factor | Turnover / month | Measured cost (bp / month) | Break-even half-spread (bp) | Research net IR: flat 10 bp → measured |
|---|---:|---:|---:|---:|
| gross_profitability | 13% | 3.2 | 248 | 0.94 → 0.88 |
| asset_growth | 19% | 4.1 | 107 | 0.70 → 0.62 |
| book_to_market | 21% | 4.8 | 114 | 0.49 → 0.43 |
| mom_12_1 | 47% | 9.5 | 31 | 0.17 → 0.09 |
| analyst_revision | 63% | 8.8 | 23 | 0.32 → 0.22 |
| reversal_1m | 138% | 26.2 | 22 | 0.36 → 0.09 |
| iv_skew | 107% | 8.7 | 29 | 1.06 → 1.17 |
| iv_spread | 123% | 10.0 | 35 | 1.65 → 1.80 |

Break-even half-spread = gross mean / turnover: the largest per-dollar cost at which the factor
still breaks even.

As stated before seeing the data, slow factors barely change, and short-term reversal, which trades
small and illiquid names, loses most of its net return. The prediction that option signals would get
worse was wrong. Optionable stocks are large and liquid, so their measured cost per traded dollar
(about 8 bp) is below the flat 10 bp.

## Consequences

- **Admission is cost-sensitive at the margin.** Under measured costs with N = 17, gross
  profitability's Deflated Sharpe is 0.943, below the 0.95 line. The two option signals pass with
  DSR ≈ 1.00. A factor's admission can depend on the cost model as well as the trial count.
- **Frozen portfolios, re-costed with unchanged weights (IR):**

| Set | Research | Validation | Holdout |
|---|---:|---:|---:|
| governed, flat 10 bp → measured | 0.94 → 0.88 | 1.04 → 0.99 | 0.48 → 0.43 |
| naive | 0.98 → 0.91 | 0.68 → 0.60 | 0.75 → 0.68 |
| kitchen sink | 1.15 → 1.00 | 0.45 → 0.28 | 0.80 → 0.67 |

  The ranking and the holdout conclusion do not change. Doubling the imputed pre-2003 costs only
  moves research-period IRs (by ≤ 0.04).

Files: [factor_costs_by_period.csv](factor_costs_by_period.csv) ·
[research_verdict_measured.csv](research_verdict_measured.csv) ·
[research_verdict_flat10.csv](research_verdict_flat10.csv) ·
[frozen_portfolios_recosted.csv](frozen_portfolios_recosted.csv) ·
[erratum_research_n13.csv](erratum_research_n13.csv)
