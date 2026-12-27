import pandas as pd,sqlite3,numpy as np
c=sqlite3.connect('data/care.db')
s=pd.read_sql('select s.*,p.line from subscribers s join plans p using(plan_id) order by subscriber_id',c)
t=pd.read_sql('select * from tickets',c);u=pd.read_sql('select * from monthly_usage',c)
agg=t.groupby('subscriber_id').agg(tickets_90d=('ticket_id','count'),avg_resolution_hours=('resolution_hours','mean'))
h=t[t.priority=='High'].groupby('subscriber_id').size().rename('high_priority_tickets')
x=u.pivot(index='subscriber_id',columns='month',values='data_gb')
x['usage_change_pct']=((x['2026-10']-x['2026-09'])/x['2026-09']*100).round(2);x['usage_3m_avg_gb']=x[['2026-08','2026-09','2026-10']].mean(axis=1).round(2)
d=s.set_index('subscriber_id').join(agg).join(h).join(x[['usage_change_pct','usage_3m_avg_gb']]).reset_index()
d['autopay']=d.autopay.astype(int);d['avg_resolution_hours']=d.avg_resolution_hours.round(2)
cols=['subscriber_id','line','contract','tenure_months','monthly_charges_inr','support_calls_30d','autopay','tickets_90d','avg_resolution_hours','high_priority_tickets','usage_change_pct','usage_3m_avg_gb','cancellation_reason','retention_offer_declined','churned']
d[cols].to_csv('outputs/subscriber_features.csv',index=False);c.close()
