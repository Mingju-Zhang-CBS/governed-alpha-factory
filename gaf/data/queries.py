"""Exact WRDS extracts used by the study (PostgreSQL dialect, WRDS schema names).

The same filters were applied when extracting through the WRDS web query forms.
Rows are written to private-data/ and never committed.
"""

START, END = "1997-01-01", "2024-12-31"   # 3 years of history before the first formation month

QUERIES = {
    "crsp_msf": f"""
        select a.permno, a.date, a.ret, a.retx, a.prc, a.shrout, a.vol, a.cfacshr,
               b.shrcd, b.exchcd, b.siccd
        from crsp.msf a
        join crsp.msenames b
          on a.permno = b.permno and a.date between b.namedt and b.nameendt
        where a.date between '{START}' and '{END}'
          and b.shrcd in (10, 11) and b.exchcd in (1, 2, 3)
    """,
    "crsp_msedelist": f"""
        select permno, dlstdt, dlret, dlstcd from crsp.msedelist
        where dlstdt between '{START}' and '{END}'
    """,
    "ccm_link": """
        select gvkey, lpermno as permno, linktype, linkprim, linkdt, linkenddt
        from crsp.ccmxpf_lnkhist
        where linktype in ('LU', 'LC') and linkprim in ('P', 'C')
    """,
    "comp_funda": f"""
        select gvkey, datadate, fyear, at, ceq, revt, cogs, ib, oancf, txditc, pstkrv
        from comp.funda
        where indfmt = 'INDL' and datafmt = 'STD' and popsrc = 'D' and consol = 'C'
          and datadate between '{START}' and '{END}'
    """,
    "ibes_statsum": f"""
        select ticker, statpers, fpedats, meanest, medest, stdev, numest
        from ibes.statsumu_epsus
        where fpi = '1' and measure = 'EPS' and statpers between '{START}' and '{END}'
    """,
    "ibes_crsp_link": """
        select ticker, permno, sdate, edate, score from wrdsapps.ibcrsphist where score <= 2
    """,
    # OptionMetrics extracts are pulled by gaf/data/pull_optionm.py (month-end rows, yearly tables).
    "optm_vsurf": "optionm.vsurfdYYYY: secid, date, delta, impl_volatility; days = 30, delta in (50, -50, -20)",
    "optm_hvol": "optionm.hvoldYYYY: secid, date, volatility; days = 30",
    "optm_crsp_link": "wrdsapps_link_crsp_optionm.opcrsphist: secid, permno, sdate, edate, score",
    "ff_factors": f"""
        select date, mktrf, smb, hml, rmw, cma, umd, rf from ff.fivefactors_monthly
        where date between '{START}' and '{END}'
    """,
}
