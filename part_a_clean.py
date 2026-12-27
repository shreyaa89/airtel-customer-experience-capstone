import pandas as pd,numpy as np,json,hashlib
from pathlib import Path
from part_a_ingest import fetch_all
from mock_api import MockTicketAPI
from schema_check import SCHEMA,validate_record

def clean(second_pass=True):
 raw=pd.read_csv('data/raw_subscribers.csv',dtype=str,keep_default_na=False); plans=pd.read_csv('data/plans.csv');
 audit=[]
 miss=lambda s:s.astype(str).str.strip().str.lower().isin(['','na','null','none'])
 exact=raw.duplicated().sum(); ded=raw.drop_duplicates().copy(); keydup=ded.duplicated('subscriber_id').sum()
 audit=[('rows',len(raw)),('exact_duplicate_rows',exact),('key_duplicate_rows_after_exact',keydup),('missing_tenure_months',miss(raw.tenure_months).sum()),('missing_monthly_charges_inr',miss(raw.monthly_charges_inr).sum()),('missing_support_calls_30d',miss(raw.support_calls_30d).sum()),('missing_plan_id',miss(raw.plan_id).sum()),('contract_distinct_raw',raw.contract.nunique()),('city_distinct_raw',raw.city.nunique()),('tenure_out_of_range',pd.to_numeric(raw.tenure_months,errors='coerce').pipe(lambda x:((x<1)|(x>72)).sum())),('monthly_charges_not_positive',(pd.to_numeric(raw.monthly_charges_inr,errors='coerce')<=0).sum()),('billing_total_mismatch',int((((pd.to_numeric(raw.tenure_months,errors='coerce').between(1,72)) & (pd.to_numeric(raw.monthly_charges_inr,errors='coerce')>0)) & (pd.to_numeric(raw.total_billed_inr,errors='coerce') != pd.to_numeric(raw.tenure_months,errors='coerce')*pd.to_numeric(raw.monthly_charges_inr,errors='coerce'))).sum())),('unparseable_signup_date',pd.to_datetime(raw.signup_date,errors='coerce').isna().sum()),('unknown_plan_id',(~raw.plan_id.isin(plans.plan_id)&~miss(raw.plan_id)).sum())]
 pd.DataFrame(audit,columns=['check','value']).to_csv('outputs/audit_report.csv',index=False)
 # validation summary
 vr=[]
 for stage,df in [('raw',raw)]:
  rows=df.to_dict('records')
  cnt={};bad=0
  for rec in rows:
   problems=validate_record(rec);bad+=bool(problems)
   for f,r in problems:cnt[(f,r)]=cnt.get((f,r),0)+1
  for (f,r),n in cnt.items():vr.append((stage,f,r,n))
  vr.append((stage,'ALL','rows_with_any_violation',bad))
 # normalise
 for c in raw.columns: raw[c]=raw[c].astype(str).str.strip().str.replace(r'\s+',' ',regex=True)
 for c in raw.columns:
  if c!='cancellation_reason':raw.loc[miss(raw[c]),c]=np.nan
 raw['name']=raw.name.str.title();raw['phone']=raw.phone.str.replace(r'\D','',regex=True).str[-10:];raw['contract']=raw.contract.str.lower().str.replace(' ','-',regex=False).replace({'mnth-to-month':'month-to-month'});raw['city']=raw.city.str.title()
 raw=raw.drop_duplicates();raw['_order']=range(len(raw));raw=raw.sort_values(['last_updated','_order']).drop_duplicates('subscriber_id',keep='last')
 rejected=[]; valid=raw.plan_id.isin(plans.plan_id)&raw.plan_id.notna()
 for _,r in raw[~valid].iterrows():rejected.append(('subscriber',r.subscriber_id,'missing_plan_id' if pd.isna(r.plan_id) else 'unknown_plan_id'))
 raw=raw[valid].copy()
 for c in ['tenure_months','monthly_charges_inr','support_calls_30d','total_billed_inr','retention_offer_declined','churned']:
  raw[c]=pd.to_numeric(raw[c],errors='coerce')
 raw.loc[~raw.tenure_months.between(1,72),'tenure_months']=np.nan;raw.loc[raw.monthly_charges_inr<=0,'monthly_charges_inr']=np.nan
 for c in ['tenure_months','support_calls_30d']:
  raw[c+'_imputed']=raw[c].isna();raw[c]=raw[c].fillna(raw[c].median())
 raw['monthly_charges_inr_imputed']=raw.monthly_charges_inr.isna();raw['monthly_charges_inr']=raw.groupby('plan_id').monthly_charges_inr.transform(lambda x:x.fillna(x.median()))
 dates=pd.to_datetime(raw.signup_date,errors='coerce');raw['signup_date_invalid']=dates.isna();raw['signup_date']=dates.dt.strftime('%Y-%m-%d').fillna('')
 raw['billing_mismatch']=(raw.total_billed_inr != raw.tenure_months*raw.monthly_charges_inr)&(~raw.tenure_months_imputed)&(~raw.monthly_charges_inr_imputed)
 for c in ['tenure_months','support_calls_30d','retention_offer_declined','churned']:raw[c]=raw[c].fillna(0).astype(int)
 cols=['subscriber_id','name','phone','city','plan_id','contract','tenure_months','monthly_charges_inr','support_calls_30d','autopay','signup_date','cancellation_reason','retention_offer_declined','churned','tenure_months_imputed','monthly_charges_inr_imputed','support_calls_30d_imputed','billing_mismatch','signup_date_invalid']
 cleaned=raw[cols].sort_values('subscriber_id').reset_index(drop=True);cleaned.to_csv('data/clean/subscribers.csv',index=False)
 for stage,df in [('clean',cleaned)]:
  bad=0;cnt={}
  for rec in df.astype(str).to_dict('records'):
   ps=validate_record(rec);bad+=bool(ps)
   for f,r in ps:cnt[(f,r)]=cnt.get((f,r),0)+1
  for (f,r),n in cnt.items():vr.append((stage,f,r,n))
  vr.append((stage,'ALL','rows_with_any_violation',bad))
 pd.DataFrame(vr,columns=['stage','field','rule','violations']).to_csv('outputs/validation_report.csv',index=False)
 apirows,st=fetch_all(MockTicketAPI(),sleep=lambda x:None); seen=set();apirows=[x for x in apirows if not (x['ticket_id'] in seen or seen.add(x['ticket_id']))]
 good=set(cleaned.subscriber_id);tickets=[]
 for t in apirows:
  if t['subscriber_id'] not in good:rejected.append(('ticket',t['ticket_id'],'orphan_subscriber'))
  else:tickets.append(t)
 td=pd.DataFrame(tickets).sort_values('ticket_id');td.to_csv('data/clean/tickets.csv',index=False)
 u=pd.read_csv('data/monthly_usage.csv');u=u[u.subscriber_id.isin(good)];u.to_csv('data/clean/monthly_usage.csv',index=False)
 for _,r in pd.read_csv('data/monthly_usage.csv').query('subscriber_id not in @good').iterrows():rejected.append(('monthly_usage',r.subscriber_id+'|'+r.month,'orphan_subscriber'))
 pd.DataFrame(rejected,columns=['entity','record_id','reason']).to_csv('outputs/rejected_rows.csv',index=False)
 h=hashlib.sha256(Path('data/clean/subscribers.csv').read_bytes()).hexdigest()
 if second_pass:
  clean(second_pass=False)
 h2=hashlib.sha256(Path('data/clean/subscribers.csv').read_bytes()).hexdigest()
 json.dump({'exact_duplicates_dropped':int(exact),'stale_key_duplicates_dropped':int(keydup),'rejected_subscribers':int((~valid).sum()),'imputed_tenure_months':int(cleaned.tenure_months_imputed.sum()),'imputed_monthly_charges_inr':int(cleaned.monthly_charges_inr_imputed.sum()),'imputed_support_calls_30d':int(cleaned.support_calls_30d_imputed.sum()),'billing_mismatch_flagged':int(cleaned.billing_mismatch.sum()),'signup_date_invalid_flagged':int(cleaned.signup_date_invalid.sum()),'subscribers_out':len(cleaned),'tickets_out':len(td),'usage_rows_out':len(u),'rejected_tickets':sum(x[0]=='ticket' for x in rejected),'rejected_usage_rows':sum(x[0]=='monthly_usage' for x in rejected),'sha256_run1':h,'sha256_run2':h2},open('outputs/clean_log.json','w'),indent=2)
if __name__=='__main__':clean()
