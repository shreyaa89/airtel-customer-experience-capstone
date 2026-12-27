import pandas as pd,numpy as np,json
from scipy import stats
from pathlib import Path
Path('outputs').mkdir(exist_ok=True)
d=pd.read_csv('data/clean/tickets.csv');d['created_at']=pd.to_datetime(d.created_at);x=d[d.resolution_hours.notna()].copy();v=x.resolution_hours
vals={'n':len(v),'mean':v.mean(),'median':v.median(),'std_sample':v.std(),'std_population':v.std(ddof=0),'skew':v.skew(),'q1':v.quantile(.25),'q3':v.quantile(.75)}
pd.DataFrame(vals.items(),columns=['metric','value']).to_csv('outputs/descriptives.csv',index=False)
q1,q3=v.quantile([.25,.75]);iqr=q3-q1
pd.DataFrame([('IQR',k,int((v>q3+k*iqr).sum())) for k in [1,1.5,3]]+[('z-score',3,int((abs((v-v.mean())/v.std(ddof=0))>3).sum()))],columns=['method','parameter','count']).to_csv('outputs/outliers.csv',index=False)
pop=x.city.value_counts(normalize=True); sam=[]
for n,z in [('srs',x.sample(400,random_state=7)),('stratified',x.groupby('city',group_keys=False).sample(frac=400/len(x),random_state=7)),('convenience',x.sort_values(['city','ticket_id']).head(400))]:
 tvd=.5*sum(abs(z.city.value_counts(normalize=True).get(c,0)-pop.get(c,0)) for c in set(pop.index)|set(z.city));sam.append((n,len(z),abs(z.resolution_hours.mean()-v.mean()),tvd))
pd.DataFrame(sam,columns=['method','n','mean_error','city_tvd']).to_csv('outputs/sampling.csv',index=False)
rng=np.random.default_rng(42);means=[rng.choice(v.to_numpy(),50,replace=True).mean() for _ in range(500)];json.dump({'empirical_sd_of_means':float(np.std(means,ddof=1)),'theoretical_se':float(v.std(ddof=0)/np.sqrt(50)),'ratio':float(np.std(means,ddof=1)/(v.std(ddof=0)/np.sqrt(50))),'skew_of_means':float(pd.Series(means).skew()),'skew_of_population':float(v.skew())},open('outputs/clt.json','w'),indent=2)
# hypothesis tests
wk=x.created_at.dt.dayofweek<5;a=x.loc[wk,'resolution_hours'];b=x.loc[~wk,'resolution_hours'];dof=len(a)+len(b)-2
T1=(v.mean()-24)/(v.std(ddof=1)/np.sqrt(len(v)));T2=(a.mean()-b.mean())/np.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b));ag=pd.read_csv('data/agents.csv');diff=ag.hours_before-ag.hours_after;T3=diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff)))
groups=[x.loc[x.city==c,'resolution_hours'] for c in ['Bengaluru','Delhi','Hyderabad','Mumbai']];F,p4=stats.f_oneway(*groups);ct=pd.crosstab(x[x.city.isin(['Bengaluru','Delhi','Hyderabad','Mumbai'])].city,x[x.city.isin(['Bengaluru','Delhi','Hyderabad','Mumbai'])].channel);chi,p5,df5,_=stats.chi2_contingency(ct)
rows=[('T1','one sample mean vs 24',T1,len(v)-1,2*stats.t.sf(abs(T1),len(v)-1)),('T2','weekday vs weekend',T2,dof,2*stats.t.sf(abs(T2),dof)),('T3','paired agent hours',T3,len(diff)-1,2*stats.t.sf(abs(T3),len(diff)-1)),('T4','metro city ANOVA',F,3,p4),('T5','city and channel chi-square',chi,df5,p5)]
pd.DataFrame([(i,d,s,df,p,'reject_H0' if p<.05 else 'fail_to_reject_H0') for i,d,s,df,p in rows],columns=['test_id','description','statistic','df','p_value','decision']).to_csv('outputs/hypothesis_tests.csv',index=False)
ci=[]
for c,g in zip(['Bengaluru','Delhi','Hyderabad','Mumbai'],groups):
 m=g.mean();se=g.std(ddof=1)/np.sqrt(len(g));tcrit=stats.t.ppf(.975,len(g)-1);ci.append((c,len(g),m,m-tcrit*se,m+tcrit*se))
pd.DataFrame(ci,columns=['city','n','mean','ci_low','ci_high']).to_csv('outputs/confidence_intervals.csv',index=False)
err=[];popv=v.to_numpy()
for mu,n in [(24,40),(28,40),(24,160),(28,160)]:
 arr=popv-popv.mean()+mu;rng=np.random.default_rng(11);reject=0
 for _ in range(2000):
  sm=rng.choice(arr,n,replace=True);t=(sm.mean()-24)/(sm.std(ddof=1)/np.sqrt(n));reject+=abs(t)>stats.t.ppf(.975,n-1)
 err.append((mu,n,reject/2000))
pd.DataFrame(err,columns=['true_mean','sample_size','rejection_rate']).to_csv('outputs/error_rates.csv',index=False)
