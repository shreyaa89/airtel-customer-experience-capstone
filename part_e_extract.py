import pandas as pd,json
from contract import *
from mock_llm import mock_extract

def extract(ticket_id,text,max_attempts):
 feedback='';total_chars=0
 for attempt in range(1,max_attempts+1):
  prompt=build_prompt(text,feedback);total_chars+=len(prompt);raw=mock_extract(prompt,ticket_id,attempt)
  try:obj=parse(raw);problems=check(obj)
  except Exception as e:problems=['parse: '+str(e)]
  if not problems:return obj,attempt,'',total_chars
  feedback='Your previous response was invalid: '+'; '.join(problems)
 return None,max_attempts,'parse' if any(x.startswith('parse:') for x in problems) else 'validation',total_chars

def main():
 t=pd.read_csv('data/clean/tickets.csv').sort_values('ticket_id').head(300);results=[];trades=[];before=after=0
 for _,r in t.iterrows():before+=len(r.text);after+=len(clean_for_prompt(r.text))
 for n in [1,2,3]:
  accepted=calls=chars=0
  for _,r in t.iterrows():
   obj,a,fail,ch=extract(r.ticket_id,r.text,n);calls+=a;chars+=ch
   if obj:accepted+=1
   if n==2:results.append((r.ticket_id,'accepted' if obj else 'rejected',a,fail,obj.get('issue_type','') if obj else '',obj.get('urgency','') if obj else ''))
  trades.append((n,accepted,300-accepted,calls/300,chars))
 pd.DataFrame(trades,columns=['max_attempts','accepted','rejected','mean_attempts','prompt_chars']).to_csv('outputs/extraction_tradeoff.csv',index=False)
 pd.DataFrame(results,columns=['ticket_id','status','attempts','failure_reason','issue_type','urgency']).to_csv('outputs/extraction_results.csv',index=False)
 json.dump({'chars_before':before,'chars_after':after,'reduction_pct':100*(before-after)/before},open('outputs/prompt_cleaning.json','w'),indent=2)
 acc=pd.read_csv('outputs/extraction_results.csv');joined=acc.merge(t[['ticket_id','category']],on='ticket_id');mapping={'billing':'billing','router':'technical','roaming':'technical','sim':'technical','cancellation':'cancellation','other':'other'};agree=(joined[joined.status=='accepted'].apply(lambda z:z.issue_type==mapping[z.category],axis=1)).mean();json.dump({'accepted':int((acc.status=='accepted').sum()),'issue_type_agreement':float(agree)},open('outputs/extraction_quality.json','w'),indent=2)
if __name__=='__main__':main()
