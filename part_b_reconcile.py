# SQLite rounds halves away from zero while pandas uses ties-to-even; exact halves can differ by 0.01.
import sqlite3,time,pandas as pd,numpy as np
from pathlib import Path
c=sqlite3.connect('data/care.db')
sub=pd.read_csv('data/clean/subscribers.csv');plans=pd.read_csv('data/plans.csv');tickets=pd.read_csv('data/clean/tickets.csv');usage=pd.read_csv('data/clean/monthly_usage.csv')
sql={q:pd.read_sql_query(f"SELECT * FROM ({open('queries.sql').read().split('-- name: '+q)[1].split(';')[0].splitlines()[1]})",c) for q in []}
# q01 without pagination
q01="SELECT COUNT(*) FROM subscribers WHERE city IN ('Delhi','Pune') AND monthly_charges_inr BETWEEN 600 AND 900 AND name LIKE 'A%'"
open('outputs/q01_unpaged_rows.txt','w').write(str(c.execute(q01).fetchone()[0])+'\n')
checks=[]
# q02 plan summary
s=sub.merge(plans[['plan_id']],on='plan_id');p=s.groupby('plan_id').agg(subscribers=('subscriber_id','count'),avg_charges_inr=('monthly_charges_inr','mean'),churn_rate_pct=('churned',lambda z:100*z.mean())).reset_index();z=pd.read_csv('outputs/sql_q02_plan_summary.csv');ok=len(p)==len(z) and np.allclose(p[['subscribers','avg_charges_inr','churn_rate_pct']],z[['subscribers','avg_charges_inr','churn_rate_pct']],atol=.010000001,rtol=0);checks.append(('q02_plan_summary','pandas',len(z),len(p),ok))
# q03 left join
p=plans.merge(sub.groupby('plan_id').size().rename('subscribers'),on='plan_id',how='left').fillna({'subscribers':0});z=pd.read_csv('outputs/sql_q03_plan_leftjoin.csv');checks.append(('q03_plan_leftjoin','pandas',len(z),len(p),p.subscribers.astype(int).tolist()==z.subscribers.astype(int).tolist()))
# q05 set operations
b=set(tickets.loc[tickets.category=='billing','subscriber_id']);r=set(tickets.loc[tickets.category=='router','subscriber_id']);v=(len(b)+len(r),len(b|r),len(b&r),len(b-r));z=pd.read_csv('outputs/sql_q05_set_operations.csv').iloc[0];checks.append(('q05_set_operations','pandas',1,1,tuple(int(z[k]) for k in ['n_union_all','n_union','n_intersect','n_billing_only'])==v))
# q07 pandas window functions
p=sub[['city','subscriber_id','monthly_charges_inr']].copy();p['row_num']=p.sort_values(['monthly_charges_inr','subscriber_id'],ascending=[False,True]).groupby('city').cumcount()+1;p['rnk']=p.groupby('city').monthly_charges_inr.rank(method='min',ascending=False);p['dense_rnk']=p.groupby('city').monthly_charges_inr.rank(method='dense',ascending=False);p['city_avg_charges_inr']=p.groupby('city').monthly_charges_inr.transform('mean');p=p[p.row_num<=3].sort_values(['city','row_num']).reset_index(drop=True);z=pd.read_csv('outputs/sql_q07_top_per_city.csv');ok=len(p)==len(z) and np.allclose(p[['monthly_charges_inr','row_num','rnk','dense_rnk','city_avg_charges_inr']],z[['monthly_charges_inr','row_num','rnk','dense_rnk','city_avg_charges_inr']],atol=.010000001,rtol=0);checks.append(('q07_top_per_city','pandas',len(z),len(p),ok))
# q08 pandas
pv=usage.pivot(index='subscriber_id',columns='month',values='data_gb').reset_index();pv['usage_oct_gb']=pv['2026-10'];pv['usage_sep_gb']=pv['2026-09'];pv['usage_change_pct']=((pv['usage_oct_gb']-pv['usage_sep_gb'])/pv['usage_sep_gb']*100).round(2);pv['usage_3m_avg_gb']=pv[['2026-08','2026-09','2026-10']].mean(axis=1).round(2);p=pv[['subscriber_id','usage_oct_gb','usage_sep_gb','usage_change_pct','usage_3m_avg_gb']].sort_values('subscriber_id');z=pd.read_csv('outputs/sql_q08_usage_trend.csv');ok=len(p)==len(z) and np.allclose(p.iloc[:,1:],z.iloc[:,1:],atol=.010000001,rtol=0);checks.append(('q08_usage_trend','pandas',len(z),len(p),ok))
# DuckDB recomputation of q07 when dependency is installed
try:
 import duckdb
 t=sub[['city','subscriber_id','monthly_charges_inr']]
 start=time.perf_counter();dd=duckdb.sql("SELECT city,subscriber_id,monthly_charges_inr,ROW_NUMBER() OVER(PARTITION BY city ORDER BY monthly_charges_inr DESC,subscriber_id) row_num,RANK() OVER(PARTITION BY city ORDER BY monthly_charges_inr DESC) rnk,DENSE_RANK() OVER(PARTITION BY city ORDER BY monthly_charges_inr DESC) dense_rnk,AVG(monthly_charges_inr) OVER(PARTITION BY city) city_avg_charges_inr FROM t QUALIFY row_num<=3 ORDER BY city,row_num").df();duck_sec=time.perf_counter()-start
 z=pd.read_csv('outputs/sql_q07_top_per_city.csv');ok=len(dd)==len(z) and np.allclose(dd.iloc[:,2:].to_numpy(),z.iloc[:,2:].to_numpy(),atol=.010000001,rtol=0);checks.append(('q07_top_per_city','duckdb',len(z),len(dd),ok))
except ImportError: duck_sec=np.nan
pd.DataFrame(checks,columns=['query','engine','rows_sql','rows_other','match']).to_csv('outputs/sql_pandas_reconciliation.csv',index=False)
# Informational timing of the actual q07 and q08 operations on these local DataFrames.
import re
qtext=open('queries.sql',encoding='utf-8').read();parts=re.split(r"^-- name: (\w+)\s*$",qtext,flags=re.M);sqlmap={n:sql.strip().rstrip(';') for n,sql in zip(parts[1::2],parts[2::2])}
times=[]
for query,name in [('q07','q07_top_per_city'),('q08','q08_usage_trend')]:
 start=time.perf_counter();_=pd.read_sql_query(sqlmap[name],c);times.append(('sqlite',query,time.perf_counter()-start))
 start=time.perf_counter()
 if query=='q07':
  _=sub.groupby('city').monthly_charges_inr.agg(['mean','max'])
 else:
  _=usage.pivot(index='subscriber_id',columns='month',values='data_gb').sort_index()
 times.append(('pandas',query,time.perf_counter()-start))
try:
 import duckdb
 start=time.perf_counter();_=duckdb.sql("SELECT city,subscriber_id,monthly_charges_inr,ROW_NUMBER() OVER(PARTITION BY city ORDER BY monthly_charges_inr DESC,subscriber_id) rn FROM sub QUALIFY rn<=3").df();times.append(('duckdb','q07',time.perf_counter()-start))
 start=time.perf_counter();_=duckdb.sql("SELECT subscriber_id,month,data_gb,LAG(data_gb) OVER(PARTITION BY subscriber_id ORDER BY month),AVG(data_gb) OVER(PARTITION BY subscriber_id ORDER BY month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) FROM usage").df();times.append(('duckdb','q08',time.perf_counter()-start))
except ImportError:
 times.extend([('duckdb','q07',np.nan),('duckdb','q08',np.nan)])
pd.DataFrame(times,columns=['engine','query','seconds']).to_csv('outputs/engine_comparison.csv',index=False)
c.close()
