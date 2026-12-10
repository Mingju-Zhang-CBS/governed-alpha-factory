"""Pull monthly stock-level effective spreads from WRDS Intraday Indicators (run with your WRDS login).

    python -m gaf.data.pull_costs --user YOUR_WRDS_USERNAME --out private-data

Aggregation happens on the WRDS server: one row per PERMNO-month with the median daily
dollar-weighted percent effective spread. Output: iid_spread.csv.gz (licensed, git-ignored).
"""
import argparse
import os
from pathlib import Path

import pandas as pd
import psycopg2

HOST, PORT, DB = "wrds-pgdata.wharton.upenn.edu", 9737, "wrds"
YEARS = range(2003, 2025)
SQL = """
select l.permno, date_trunc('month', i.date)::date as month,
       percentile_cont(0.5) within group (order by i.effectivespread_percent_dw) as es_pct_median,
       count(*) as days
from taqmsec.wrds_iid_{y} i
join wrdsapps_link_crsp_taqm.taqmclink l
  on l.date = i.date and l.sym_root = i.sym_root
 and coalesce(l.sym_suffix, '') = coalesce(i.sym_suffix, '')
where l.date between '{y}-01-01' and '{y}-12-31'
  and i.effectivespread_percent_dw is not null and i.effectivespread_percent_dw > 0
group by l.permno, date_trunc('month', i.date)
"""


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", required=True)
    ap.add_argument("--out", type=Path, default=Path("private-data"))
    a = ap.parse_args(argv)
    os.environ.setdefault("PGPASSFILE", str(Path(os.environ.get("APPDATA", "~")) / "postgresql" / "pgpass.conf"))
    con = psycopg2.connect(host=HOST, port=PORT, dbname=DB, user=a.user, sslmode="require")
    parts = []
    for y in YEARS:
        cur = con.cursor()
        cur.execute(SQL.format(y=y))
        df = pd.DataFrame(cur.fetchall(), columns=[d[0] for d in cur.description])
        print(f"wrds_iid_{y}: {len(df):,} permno-months", flush=True)
        parts.append(df)
    con.close()
    pd.concat(parts, ignore_index=True).to_csv(a.out / "iid_spread.csv.gz", index=False)


if __name__ == "__main__":
    main()
