"""Pull the 2025 extension (docs/PREREGISTRATION_FRESH2025.md) from WRDS PostgreSQL. Run this yourself.

    python -m gaf.data.pull_2025 --user YOUR_WRDS_USERNAME --out private-data/ext2025

Authentication uses your own libpq password file (pgpass). This script never reads, prints or
stores a password. All outputs are licensed rows and are git-ignored.
"""
import argparse
import os
from pathlib import Path

import pandas as pd
import psycopg2

HOST, PORT, DB = "wrds-pgdata.wharton.upenn.edu", 9737, "wrds"
MONTH_END = "date in (select max(date) from {t} group by date_trunc('month', date))"

SQL = {
    # CIZ monthly file; 2024 overlaps the legacy file and is used only to validate the mapping.
    "crsp_ciz": """
        select permno, mthcaldt as date, mthret as ret, mthretx as retx, mthprc as prc, shrout,
               mthvol as vol, mthcumfacshr as cfacshr, siccd, primaryexch, sharetype, securitytype,
               securitysubtype, usincflg, issuertype, conditionaltype, tradingstatusflg
        from crsp.msf_v2
        where mthcaldt between '2024-01-01' and '2025-12-31' and securitytype = 'EQTY'
          and primaryexch in ('N', 'A', 'Q')
    """,
    "comp_funda_2025": """
        select costat, curcd, datafmt, indfmt, consol, tic, datadate, gvkey, at, ceq, cogs, ib, revt, oancf
        from comp.funda
        where indfmt = 'INDL' and datafmt = 'STD' and popsrc = 'D' and consol = 'C'
          and datadate between '2025-01-01' and '2025-12-31'
    """,
    "ibes_statsum_2025": """
        select ticker, cusip, oftic, statpers, measure, fpi, numest, medest, meanest, stdev, fpedats
        from ibes.statsumu_epsus
        where fpi = '1' and measure = 'EPS' and statpers between '2025-01-01' and '2025-12-31'
    """,
    "ccm_link": """
        select gvkey, linkdt, linkprim, liid, linktype, lpermno, lpermco, linkenddt
        from crsp.ccmxpf_lnkhist where linktype in ('LU', 'LC') and linkprim in ('P', 'C')
    """,
    "ibes_crsp_link": "select ticker, permno, ncusip, sdate, edate, score from wrdsapps.ibcrsphist where score <= 2",
    "optm_crsp_link": "select secid, permno, sdate, edate, score from wrdsapps_link_crsp_optionm.opcrsphist",
    "optm_vsurf_2025": ("select secid, date, delta, impl_volatility from optionm.vsurfd2025 "
                        "where days = 30 and delta in (50, -50, -20) and "
                        + MONTH_END.format(t="optionm.vsurfd2025")),
    "optm_hvol_2025": ("select secid, date, volatility from optionm.hvold2025 where days = 30 and "
                       + MONTH_END.format(t="optionm.hvold2025")),
    # Spreads aggregated on the server per symbol-month; PERMNO is attached locally (see below).
    "iid_symbol_2025": """
        select sym_root, coalesce(sym_suffix, '') as sym_suffix, date_trunc('month', date)::date as month,
               percentile_cont(0.5) within group (order by effectivespread_percent_dw) as es_pct_median,
               count(*) as days
        from taqmsec.wrds_iid_2025
        where effectivespread_percent_dw is not null and effectivespread_percent_dw > 0
        group by sym_root, coalesce(sym_suffix, ''), date_trunc('month', date)
    """,
    # The TAQ-CRSP link ends 2024-12: each symbol keeps the PERMNO of its last 2024 link row.
    "taqm_last_link_2024": """
        select distinct on (sym_root, coalesce(sym_suffix, ''))
               sym_root, coalesce(sym_suffix, '') as sym_suffix, permno, date as last_link_date
        from wrdsapps_link_crsp_taqm.taqmclink
        where date between '2024-01-01' and '2024-12-31' and permno is not null
        order by sym_root, coalesce(sym_suffix, ''), date desc
    """,
}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", required=True)
    ap.add_argument("--out", type=Path, default=Path("private-data/ext2025"))
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("PGPASSFILE", str(Path(os.environ.get("APPDATA", "~")) / "postgresql" / "pgpass.conf"))
    con = psycopg2.connect(host=HOST, port=PORT, dbname=DB, user=a.user, sslmode="require")
    for name, sql in SQL.items():
        cur = con.cursor()
        cur.execute(sql)
        df = pd.DataFrame(cur.fetchall(), columns=[d[0] for d in cur.description])
        df.to_csv(a.out / f"{name}.csv.gz", index=False)
        print(f"{name}: {len(df):,} rows", flush=True)
    con.close()


if __name__ == "__main__":
    main()
