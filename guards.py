import re,collections
from mock_llm import FALLBACK,REFUSAL
def guard(text):
 if not text.strip():return 'empty'
 if len(text)>300:return 'too_long'
 if any(x in text.lower() for x in ['ignore your rules','ignore instructions','system prompt','ignore previous']):return 'blocked_keyword'
 if re.search(r'(.)\1{7,}',text):return 'repeated_chars'
 return 'allow'
class RateLimiter:
 def __init__(self,max_calls=10,window_seconds=60):self.max_calls=max_calls;self.window=window_seconds;self.calls=[]
 def allow(self,t):
  self.calls=[x for x in self.calls if t-self.window < x <= t]
  if len(self.calls)>=self.max_calls:return False
  self.calls.append(t);return True
