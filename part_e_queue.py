import pandas as pd,json
s=pd.read_csv('data/clean/subscribers.csv');scores=pd.read_csv('outputs/churn_scores.csv');t=pd.read_csv('data/clean/tickets.csv');e=pd.read_csv('outputs/extraction_results.csv');f=pd.read_csv('outputs/subscriber_features.csv')
a=e[e.status=='accepted'].merge(t[['ticket_id','subscriber_id','created_at']],on='ticket_id').merge(scores,on='subscriber_id').merge(f[['subscriber_id','churned']],on='subscriber_id')
rank={'urgent':0,'normal':1,'low':2};band={'High':0,'Medium':1,'Low':2};a['u']=a.urgency.map(rank);a['b']=a.risk_band.map(band)
u=a.sort_values(['u','created_at','ticket_id']).head(25);r=a.sort_values(['u','b','created_at','ticket_id']).head(25)
r[['ticket_id','subscriber_id','urgency','issue_type','risk_band','churn_probability']].to_csv('outputs/priority_queue.csv',index=False)
base=f.churned.mean();ur=u.drop_duplicates('subscriber_id').churned.mean();rr=r.drop_duplicates('subscriber_id').churned.mean();json.dump({'base_churn_rate':base,'urgency_only_distinct_subscribers':u.subscriber_id.nunique(),'urgency_only_churn_rate':ur,'risk_aware_distinct_subscribers':r.subscriber_id.nunique(),'risk_aware_churn_rate':rr,'risk_aware_lift':rr/base,'urgency_only_low_band_tickets':int((u.risk_band=='Low').sum())},open('outputs/queue_evaluation.json','w'),indent=2)
