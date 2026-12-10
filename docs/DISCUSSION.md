# Technical discussion

1. Asset growth passes a single t-test (t = 2.53) but fails Romano-Wolf (p = 0.069). What does
   step-down control assume about the joint distribution of the 13 return series, and why does a
   block bootstrap matter here?
2. The Deflated Sharpe needs the number of trials. Which trials belong in that count: variants, other
   people's papers, ideas abandoned before coding? How does the ledger approximate it?
3. Gross profitability has FF5+UMD alpha t = 4.15 in research but ≈ 0 in the holdout. Is that decay,
   absorption into RMW, or noise? Which test would distinguish them?
4. The holdout cannot rank the admission rules (IR of about 1.0 needed for t = 2 over 48 months).
   How would you design a more powerful comparison without reusing the holdout?
5. Analyst revision is the best holdout factor but was rejected in research. Why is adding it now a
   research error, and what would a legitimate follow-up look like?
6. Which point-in-time assumptions are most likely to bias results: the 6-month Compustat lag,
   I/B/E/S statistics dates, link-table validity or the delisting fill?

[Methods](METHODS.md) · [Results](../reports/REPORT.md)
