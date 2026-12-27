import pandas as pd,numpy as np,random
raw=pd.read_csv('data/raw_subscribers.csv',dtype=str,keep_default_na=False)
clean=pd.read_csv('data/clean/subscribers.csv')
raw=raw.drop_duplicates().sort_values('last_updated').drop_duplicates('subscriber_id',keep='last')
raw['charges']=pd.to_numeric(raw.monthly_charges_inr,errors='coerce');raw.loc[raw.charges<=0,'charges']=np.nan
valid=clean[['subscriber_id','plan_id','monthly_charges_inr']].merge(raw[['subscriber_id','charges']],on='subscriber_id')
valid=valid[valid.charges.notna()].sort_values('subscriber_id').reset_index(drop=True)
ix=random.Random(7).sample(range(len(valid)),200);test=valid.iloc[ix];train=valid.drop(ix)
rows=[]
for name,vals in [('global_mean',test.charges*0+train.charges.mean()),('global_median',test.charges*0+train.charges.median()),('plan_median',test.plan_id.map(train.groupby('plan_id').charges.median()))]:rows.append((name,float(np.mean(abs(test.charges.to_numpy()-vals.to_numpy())))))
pd.DataFrame(rows,columns=['strategy','mae_inr']).to_csv('outputs/imputation_experiment.csv',index=False)
