SELECT
    comp_na_daily_all.funda.costat,
    comp_na_daily_all.funda.curcd,
    comp_na_daily_all.funda.datafmt,
    comp_na_daily_all.funda.indfmt,
    comp_na_daily_all.funda.consol,
    comp_na_daily_all.funda.tic,
    comp_na_daily_all.funda.datadate,
    comp_na_daily_all.funda.gvkey,
    comp_na_daily_all.funda.at,
    comp_na_daily_all.funda.ceq,
    comp_na_daily_all.funda.cogs,
    comp_na_daily_all.funda.ib,
    comp_na_daily_all.funda.revt,
    comp_na_daily_all.funda.oancf

FROM comp_na_daily_all.funda
LEFT JOIN (
    SELECT
        gvkey
    FROM comp_na_daily_all.company
) AS id_table 

ON comp_na_daily_all.funda.gvkey = id_table.gvkey

WHERE comp_na_daily_all.funda.datadate BETWEEN
    '1995-01-01'::date AND '2024-12-31'::date

AND ("comp_na_daily_all"."funda"."consol" = ANY (ARRAY['C']) AND "comp_na_daily_all"."funda"."indfmt" = ANY (ARRAY['INDL','FS']) AND "comp_na_daily_all"."funda"."datafmt" = ANY (ARRAY['STD']) AND "comp_na_daily_all"."funda"."curcd" = ANY (ARRAY['USD','CAD']) AND "comp_na_daily_all"."funda"."costat" = ANY (ARRAY['A','I']))
