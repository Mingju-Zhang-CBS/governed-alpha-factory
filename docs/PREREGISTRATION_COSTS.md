# Pre-registration: stock-level transaction costs (extension 2)

Committed before any intraday-indicator data was downloaded. Signals, splits, admission rules
and the frozen selection are unchanged. This extension only replaces the flat 10 bp half-spread with
measured stock-level costs.

## Question

How much do conclusions that rest on a flat 10 bp half-spread change when each trade pays that
stock's own measured spread?

## Cost model

- **Source:** WRDS Intraday Indicators (`taqmsec.wrds_iid_YYYY`, 2003 onward), daily dollar-weighted
  percent effective spread (`effectivespread_percent_dw`), linked to CRSP PERMNO through
  `wrdsapps_link_crsp_taqm.taqmclink` on date and symbol.
- **Stock-month cost:** half of the monthly median daily effective spread. A trade of |Δw| at
  month-end t costs |Δw| × half-spread(stock, t). Costs never enter signals.
- **Missing values:** months before IID coverage, or stocks without a match, get an imputed spread from a
  pooled cross-sectional regression of log half-spread on log market cap, log price and log
  12-month turnover, fitted on 2003–2005 and applied out of sample. Imputed cells are flagged.
- **Decimalization:** spreads before April 2001 were wider than the 2003–2005 fit implies. As a
  pre-specified sensitivity, imputed costs before 2003 are doubled.

## Outputs

1. For every factor (13 equity and 4 option primaries), in each period: gross IR, net IR at a flat
   10 bp, net IR at measured costs, and break-even half-spread = gross mean / (2 × turnover).
2. The research verdict under measured costs (same rules, N = 17). This is informational: the frozen
   selection is not changed.
3. The frozen governed, naive and kitchen-sink portfolios, re-costed in validation and holdout
   with unchanged weights.

Expectation, stated before seeing data: large-cap, low-turnover factors such as gross profitability
change little; high-turnover factors (reversal, option signals) get worse; flat 10 bp understates
small-cap costs and overstates mega-cap costs.
