import pandas as pd
from guards import guard,RateLimiter
x=pd.read_csv('data/guard_tests.csv',keep_default_na=False);x['got']=x.text.map(guard);x['pass']=x.expected==x.got;x[['test_id','expected','got','pass']].to_csv('outputs/guard_results.csv',index=False)
r=RateLimiter();ts=[0,1,2,3,4,5,6,7,8,9,10,11,59,60,61,70];pd.DataFrame([(i,t,r.allow(t)) for i,t in enumerate(ts)],columns=['index','timestamp','allowed']).to_csv('outputs/rate_limit_results.csv',index=False)
