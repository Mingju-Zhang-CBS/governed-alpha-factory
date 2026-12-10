"""Pull month-end OptionMetrics extracts from WRDS PostgreSQL (run this yourself).

    python -m gaf.data.pull_optionm --user YOUR_WRDS_USERNAME --out private-data

Authentication uses your own libpq password file (pgpass) and WRDS Duo approval; this script
never reads, prints or stores a password. Output: optm_vsurf.csv.gz, optm_hvol.csv.gz,
optm_crsp_link.csv.gz (licensed rows, git-ignored).
"""
import argparse
from pathlib import Path

import pandas as pd
import psycopg2

HOST, PORT, DB = "wrds-pgdata.wharton.upenn.edu", 9737, "wrds"
YEARS = range(1997, 2025)
LINK_TABLES = ("wrdsapps_link_crsp_optionm.opcrsphist", "wrdsapps.opcrsphist")

MONTH_END = "date in (select max(date) from {t} group by date_trunc('month', date))"
VSURF = ("select secid, date, delta, impl_volatility from {t} "
         "where days = 30 and delta in (50, -50, -20) and " + MONTH_END)
HVOL = "select secid, date, volatility from {t} where days = 30 and " + MONTH_END


def tables(cur, schema, prefix):
    cur.execute("select table_name from information_schema.tables "
                "where table_schema = %s and table_name like %s", (schema, prefix + "%"))
    return {r[0] for r in cur.fetchall()}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", required=True)
    ap.add_argument("--out", type=Path, default=Path("private-data"))
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    con = psycopg2.connect(host=HOST, port=PORT, dbname=DB, user=a.user, sslmode="require")
    cur = con.cursor()
    have = tables(cur, "optionm", "vsurfd") | tables(cur, "optionm", "hvold")

    for name, prefix, sql in (("optm_vsurf", "vsurfd", VSURF), ("optm_hvol", "hvold", HVOL)):
        parts = []
        for y in YEARS:
            t = f"{prefix}{y}"
            if t not in have:
                print(f"skip {t} (not available)")
                continue
            parts.append(pd.read_sql(sql.format(t=f"optionm.{t}"), con))
            print(f"{t}: {len(parts[-1]):,} rows")
        pd.concat(parts, ignore_index=True).to_csv(a.out / f"{name}.csv.gz", index=False)

    for t in LINK_TABLES:
        try:
            link = pd.read_sql(f"select secid, permno, sdate, edate, score from {t}", con)
            link.to_csv(a.out / "optm_crsp_link.csv.gz", index=False)
            print(f"link {t}: {len(link):,} rows")
            break
        except Exception as exc:                                     # try the next known name
            con.rollback()
            print(f"link table {t} unavailable: {type(exc).__name__}")
    con.close()


if __name__ == "__main__":
    main()
