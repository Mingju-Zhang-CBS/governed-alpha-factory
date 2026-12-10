# Methods and input contracts

## Data and point-in-time rules

| Input | Source | Timing rule |
|---|---|---|
| Monthly returns, price, shares, volume | CRSP legacy monthly stock file (WRDS) | Known at month-end close. |
| Delisting returns | Same file, delisting events | Compounded into the delisting month; missing performance delists (codes 500–599) set to −30% (Shumway 1997). |
| Annual fundamentals | Compustat `funda` (INDL, STD, consolidated) | Visible 6 months after fiscal year end, carried forward at most ~18 months. |
| CRSP–Compustat link | CCM `ccmxpf_lnkhist`, link types LU/LC, primary P/C | A fundamental row is used only if its `datadate` falls inside the link's validity window. |
| Analyst consensus | I/B/E/S unadjusted summary, EPS, FY1 | Visible at the statistics period date (month-end). |
| I/B/E/S–CRSP link | WRDS IBES CRSP link, score ≤ 2 | Date-valid on `sdate`–`edate`. |
| Benchmark factors | Ken French library: FF5 (2×3) and momentum | Used only in spanning regressions. |

Universe at each month-end: share codes 10/11, NYSE/AMEX/Nasdaq, price ≥ $5, current return available,
top 3,000 by market cap on that date. Letter-coded CRSP returns are treated as missing. Exact extracts:
[docs/wrds_sql](wrds_sql).

The only forward-looking column is `fwd_ret`, the next month's return, and only when the next
observation is the next calendar month. A test corrupts every input after a cutoff (permuting
prices and returns, rescaling fundamentals that become visible after it) and requires every signal
at or before the cutoff to be bit-identical.

## Factors

Each factor is signed by its published hypothesis. No sign is fitted to data.

| Factor | Definition at month t | Reference |
|---|---|---|
| mom_12_1 | Sum of log returns t−11…t−1, contiguous history | Jegadeesh & Titman (1993) |
| reversal_1m | −return in t | Jegadeesh (1990); Lehmann (1990) |
| size | −log market cap (control) | Banz (1981) |
| book_to_market | Book equity / market cap, book > 0 | Fama & French (1992) |
| gross_profitability | (Revenue − COGS) / total assets | Novy-Marx (2013) |
| asset_growth | −(assets / lagged assets − 1) | Cooper, Gulen & Schill (2008) |
| accruals | −(income before EI − operating cash flow) / average assets | Sloan (1996) |
| net_issuance | −log(split-adjusted shares / shares 12 months earlier) | Pontiff & Woodgate (2008) |
| low_volatility | −36-month return standard deviation (≥ 24 obs) | Ang et al. (2006) |
| illiquidity | log 12-month mean of \|r\| / dollar volume | Amihud (2002) |
| low_turnover | −12-month mean of volume / shares | Datar, Naik & Radcliffe (1998) |
| analyst_revision | 3-month change in FY1 consensus / price | Chan, Jegadeesh & Lakonishok (1996) |
| low_dispersion | −forecast std / \|mean\|, ≥ 2 estimates | Diether, Malloy & Scherbina (2002) |

## Portfolio construction and costs

At each date, the signal is cross-sectionally ranked to [−0.5, 0.5], demeaned within 2-digit SIC
industry, and scaled to unit gross exposure. The monthly return is Σ wᵢ · rᵢ,t+1. Turnover is
Σ |wᵢ,t − wᵢ,t−1| over both legs (weight drift ignored). Each traded dollar pays one half-spread:
cost = Σ |Δwᵢ| × half-spreadᵢ, flat 10 bp or the stock's measured spread ([costs](../reports/costs/REPORT_COSTS.md)).
The first release charged twice this amount; see the erratum. Rank IC is the
Spearman correlation between the signal and the next-month return.

## Statistics

- **IR** = mean / sd × √12; **t** = mean / sd × √T.
- **Spanning alpha:** OLS on FF5 + UMD with Newey-West (6 lags) standard errors.
- **Harvey-Liu-Zhu:** t > 3.
- **Benjamini-Yekutieli:** FDR at 10% on one-sided p-values, valid under arbitrary dependence.
- **Romano-Wolf:** step-down max-t adjusted p-values with a circular block bootstrap (6-month blocks,
  2,000 draws) of mean-centred returns, monotonicity enforced.
- **Deflated Sharpe** (Bailey & López de Prado 2014): Prob(true SR > E[max SR | N nulls]), with
  skewness and kurtosis adjustment. N is the number of trials recorded in the ledger. The null
  variance of SR estimates is set to 1/T because cross-trial variance is inflated by genuine and
  sign-reversed effects.

## Admission, combination and holdout

These rules are fixed in [PREREGISTRATION.md](PREREGISTRATION.md) and [HOLDOUT.md](HOLDOUT.md).

1. **Admission:** governed (all corrections pass), naive (t > 1.96), kitchen sink (all factors),
   followed by a greedy 0.5 absolute-correlation cap in research t order.
2. **Combination:** weights are estimated on research data only: equal, inverse volatility, or
   Σ⁻¹μ with Σ shrunk 50% toward its diagonal (negative weights set to zero). Each portfolio is
   scaled to 10% research-period volatility.
3. **Selection:** for each set, the method with the highest validation IR is chosen.
4. **Freeze and holdout:** the selection is written to `reports/frozen_selection.json` and the
   commit is tagged. The holdout command recomputes the file hash and refuses to run unless it
   equals the hash stored under the tag.

## Worked example

Gross profitability's corrected research IR is 0.94 over 191 months: a monthly Sharpe of 0.27 and
t = 3.73. With 13 recorded trials and null SR variance 1/191, the expected maximum monthly SR across
13 null trials is 0.12. Under normal returns, the Deflated Sharpe of 0.27 against 0.12 is 0.977.
With the factor's own skewness and kurtosis it is 0.970, the reported value.

The same backtest crosses below 0.95 at about 30 trials. It gives 0.88 after 100 trials and 0.75
after 500, when the expected maximum null SR is 0.22. A factor's significance depends on how many
factors were tried before it.

[Results](../reports/REPORT.md) · [Provenance](PROVENANCE.md) · [Discussion](DISCUSSION.md)
