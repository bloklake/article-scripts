import duckdb

c = duckdb.connect()
c.sql("create view l as select *,to_timestamp(ts) at time zone 'UTC' t from 'data/liquidations.parquet'")
q = lambda s: print(c.sql(s).fetchall())
print("by app")
q(
    "select app,count(*),round(sum(col_usd)/1e6,2),round(sum(debt_usd)/1e6,2),round(sum(col_usd)/(select sum(col_usd) from l),4) from l group by 1 order by 3 desc"
)
print("total")
q(
    'select count(*),count(distinct "user"),count(distinct liq),sum(col_usd),sum(debt_usd),sum(col_usd)-sum(debt_usd),sum(col_usd)/sum(debt_usd)-1,median(col_usd),median(debt_usd),count(*) filter(bad_usd>0),sum(bad_usd) from l'
)
print("daily")
q("select t::date,count(*),round(sum(col_usd)/1e6,2),round(sum(debt_usd)/1e6,2) from l group by 1 order by 1")
print("top hours")
q("select date_trunc('hour',t),round(sum(col_usd)/1e6,2) x from l group by 1 order by 2 desc limit 4")
print("debt token")
q(
    "select debt,round(sum(debt_usd)/1e6,3),round(sum(debt_usd)/(select sum(debt_usd) from l),4) from l group by 1 order by 2 desc"
)
print("collateral")
q(
    "select col,round(sum(col_usd)/1e6,3),round(sum(col_usd)/(select sum(col_usd) from l),4) from l group by 1 order by 2 desc"
)
print("liquidators")
q(
    "select liq,round(sum(col_usd)/1e6,2),round(sum(col_usd)/(select sum(col_usd) from l),4),count(*) from l group by 1 order by 2 desc limit 4"
)
print("users")
q('select "user",round(sum(col_usd)/1e6,2),count(*) from l group by 1 order by 2 desc limit 3')
print("top10 app-user / users")
q(
    'select (select sum(x) from (select sum(col_usd) x from l group by app,"user" order by 1 desc limit 10))/sum(col_usd),(select sum(x) from (select sum(col_usd) x from l group by "user" order by 1 desc limit 10))/sum(col_usd) from l'
)
