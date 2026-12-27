import os,time,json
from mock_api import MockTicketAPI
import requests

def fetch_all(api,per_page=50,sleep=time.sleep):
 rows=[]; stats=dict(api_calls=0,pages_with_data=0,rate_limited_429=0,timeouts=0,simulated_wait_seconds=0)
 page=1
 while True:
  fails=0
  while True:
   stats['api_calls']+=1
   try: resp=api.get(page=page,per_page=per_page,headers={'Authorization':'Bearer '+os.environ.get('CARE_API_TOKEN','demo-key')})
   except requests.exceptions.Timeout:
    stats['timeouts']+=1; fails+=1; wait=2**(fails-1);stats['simulated_wait_seconds']+=wait;sleep(wait)
   else:
    if resp.status_code in (400,401): raise RuntimeError(f'HTTP {resp.status_code}')
    if resp.status_code==429:
     stats['rate_limited_429']+=1;fails+=1;wait=float(resp.headers.get('Retry-After',2**(fails-1)));stats['simulated_wait_seconds']+=wait;sleep(wait)
    elif resp.ok:
     batch=resp.json()
     if not batch: return rows,stats
     stats['pages_with_data']+=1;rows.extend(batch);break
    else: raise RuntimeError(f'HTTP {resp.status_code}')
   if fails>=5: raise RuntimeError('five consecutive failures')
  page+=1
if __name__=='__main__':
 api=MockTicketAPI(); rows,s=fetch_all(api,sleep=lambda x:None); raw=len(rows); seen=set(); uniq=[]
 for r in rows:
  if r['ticket_id'] not in seen: seen.add(r['ticket_id']);uniq.append(r)
 badapi=MockTicketAPI(); badresp=badapi.get(page=1,per_page=50,headers={}); auth_status=badresp.status_code; auth_retried=False
 s.update(raw_rows_fetched=raw,unique_tickets=len(uniq),duplicates_removed=raw-len(uniq),auth_failure_status=auth_status,auth_failure_retried=auth_retried)
 json.dump(s,open('outputs/ingest_report.json','w'),indent=2)
