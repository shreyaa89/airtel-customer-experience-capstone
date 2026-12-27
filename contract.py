import json
from mock_llm import FALLBACK,REFUSAL
CONTRACT={'reasoning':{'type':'string'},'customer_name':{'type':['string','null']},'product':{'type':['string','null']},'issue_type':{'type':'enum','allowed':['billing','technical','cancellation','other']},'urgency':{'type':'enum','allowed':['urgent','normal','low']},'refund_requested':{'type':'boolean'},'amount_inr':{'type':['number','null']}}
def clean_for_prompt(text):return ' '.join(text.replace('!','').split())
def build_prompt(text,feedback=''):
 return 'Write only valid JSON following this contract\n'+json.dumps(CONTRACT)+'\n'+(feedback+'\n' if feedback else '')+'MESSAGE: '+clean_for_prompt(text)
def parse(raw):
 import json
 x=json.loads(raw)
 if not isinstance(x,dict):raise ValueError('not a JSON object')
 return x
def check(result):
 problems=[]
 for k,r in CONTRACT.items():
  if k not in result:problems.append('missing '+k);continue
  v=result[k];typ=r['type']
  if typ=='string' and not isinstance(v,str):problems.append('wrong type '+k)
  elif typ=='boolean' and not isinstance(v,bool):problems.append('wrong type '+k)
  elif typ==['string','null'] and v is not None and not isinstance(v,str):problems.append('wrong type '+k)
  elif typ==['number','null'] and v is not None and (isinstance(v,bool) or not isinstance(v,(int,float))):problems.append('wrong type '+k)
  elif typ=='enum' and v not in r['allowed']:problems.append('invalid '+k)
 return problems
