SCHEMA={"subscriber_id":{"type":"str","required":True},"plan_id":{"type":"str","required":True,"allowed":["P01","P02","P03","P04","P05","P06","P07","P08"]},"contract":{"type":"str","required":True,"allowed":["month-to-month","one-year","two-year"]},"tenure_months":{"type":"int","required":True,"min":1,"max":72},"monthly_charges_inr":{"type":"float","required":True,"min":1,"max":3000},"support_calls_30d":{"type":"int","required":True,"min":0,"max":20},"autopay":{"type":"str","required":True,"allowed":["Yes","No"]}}
def validate_record(record,schema=SCHEMA):
 out=[]
 for f,r in schema.items():
  v=str(record.get(f,'')).strip()
  if v.lower() in ('','na','null','none'):
   if r.get('required'):out.append((f,'required'))
   continue
  if r['type']=='int':
   try:x=int(float(v))
   except:out.append((f,'type'));continue
  elif r['type']=='float':
   try:x=float(v)
   except:out.append((f,'type'));continue
  else:x=v
  if 'min'in r and x<r['min']:out.append((f,'min'))
  if 'max'in r and x>r['max']:out.append((f,'max'))
  if 'allowed'in r and x not in r['allowed']:out.append((f,'allowed'))
 return out
