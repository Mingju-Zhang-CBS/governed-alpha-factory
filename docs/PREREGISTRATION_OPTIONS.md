# Pre-registration: option-implied signals (extension 1)

Committed before any OptionMetrics data was downloaded. The equity study's rules, splits and
frozen selection are unchanged.

## Question

Do option-implied signals add information about next-month stock returns beyond the 13 equity
factors and the frozen governed portfolio? Options traders may be informed (Easley, O'Hara &
Srinivas 1998; Pan & Poteshman 2006). If so, the information should appear in implied-volatility
shapes before it appears in stock prices.

## Data (OptionMetrics via WRDS, month-end observations only)

- Volatility surface `optionm.vsurfdYYYY`: 30-day, call delta 50, put delta −50, put delta −20.
- Historical volatility `optionm.hvoldYYYY`: 30-day realized volatility.
- Link: WRDS OptionMetrics–CRSP link, score ≤ 2, date-valid.
- Signals at month-end t use only observations dated ≤ t.

## Signals (signed by the cited hypothesis; no sign is fitted)

| Signal | Definition at t | Hypothesis | Reference |
|---|---|---|---|
| `iv_skew` | −(IV put Δ−20 − IV call Δ50) | Steep downside skew reflects informed pessimism → lower returns | Xing, Zhang & Zhao (2010) |
| `iv_spread` | IV call Δ50 − IV put Δ−50 | Put-call parity deviations reveal informed trading direction | Cremers & Weinbaum (2010) |
| `iv_minus_rv` | IV call Δ50 − RV30 | Realized-minus-implied spread predicts returns negatively | Bali & Hovakimian (2009) |
| `d_iv_call_put` | ΔIV call Δ50 − ΔIV put Δ−50 over one month | Call-IV increases predict highs; put-IV increases predict lows | An, Ang, Bali & Cakici (2014) |

Universe: the existing top-3,000 universe intersected with stocks that have all required option
fields at t. Portfolio construction, costs and statistics are identical to the equity study.

## Governance

The trial count is cumulative. The four new research trials are added to the 13 already in the
ledger, so N = 17 for the Deflated Sharpe, and Romano-Wolf and BY-FDR are applied jointly to all 17
research series. Admission uses the governed rule from [PREREGISTRATION.md](PREREGISTRATION.md).

## Timing robustness (pre-specified)

Option closes are 15 minutes after stock closes, and nonsynchronous prices can create spurious
predictability (Battalio & Schultz 2006). Every option signal is therefore also evaluated lagged by
one month (`*_lag1`). Those variants are recorded as trials. A signal whose effect disappears when
lagged is reported as a timing artifact, not as a finding.

## Periods and the reused holdout

Research 2000–2015 and validation 2016–2020 as before. The 2021–2024 window was already opened for
the equity study. For these signals it is a first evaluation, but it is not an untouched period,
and results there are labelled **"reused holdout"**.

## Primary tests

1. **Admission:** which option signals pass the governed rule on research data with N = 17.
2. **Incremental value (validation and reused holdout):** alpha t-statistic of each admitted option
   signal regressed on FF5 + UMD **plus** the frozen governed equity portfolio (Newey-West, 6 lags).
3. **Combination:** governed equity set plus admitted option signals, with equal weights, compared
   with the frozen governed portfolio. No re-weighting on validation or holdout data.

All outcomes are reported, including no admitted signal.
