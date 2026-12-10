# crsp_msf extract (WRDS web query, legacy SIZ monthly stock file, query 12009219, 2026-12-09)

- Product: CRSP Legacy Annual Update, Monthly Stock File (`crsp_a_stock.msf` with names/delisting events)
- Dates: 1997-01 to 2024-12; company codes: entire database
- Variables: shrcd exchcd siccd prc vol ret retx shrout dlstcd dlret cfacshr (+ permno, date)
- Output: CSV, gzip, YYYY-MM-DD. 2,614,157 rows.
- Filters applied locally in `gaf.data.load`: shrcd in (10, 11), exchcd in (1, 2, 3); letter-coded returns -> NaN.
