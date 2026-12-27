import streamlit as st,json
from guards import guard
from rag import answer
from mock_llm import FALLBACK,REFUSAL
@st.cache_resource
def load_store():return True
load_store();st.title('Airtel Care Desk')
if 'history' not in st.session_state:st.session_state.history=[]
q=st.text_input('Ask the care desk',key='question')
if st.button('Ask',key='ask'):
 decision=guard(q)
 if decision!='allow':out='Blocked: '+decision;st.warning(out)
 else:
  choice=json.load(open('outputs/rag_choice.json',encoding='utf-8'));out=answer(q,choice['strategy'],choice['k'],choice['threshold'])
  if out in (FALLBACK,REFUSAL):st.error(out)
  else:st.success(out)
 st.session_state.history.append({'question':q,'outcome':out})
st.sidebar.markdown('### History')
for h in st.session_state.history:st.sidebar.markdown(f"**{h['question']}** — {h['outcome']}");st.sidebar.divider()
